#!/usr/bin/env python3
"""Martini on the Pi: shift lights on a Pimoroni Blinkt! and a live feed for the Martini app.

Runs on a Raspberry Pi Zero 2 W (or any Pi) with a Blinkt! on the GPIO header.
Serves the Martini web app at http://<pi>.local:8080 and talks to it over a small JSON API:

  GET  /api/hello      who am I, current settings
  GET  /api/events     live state as Server-Sent Events (about 20 a second)
  POST /api/replay     play a run sent by the app (time, rpm, gear, mph, throttle arrays)
  POST /api/sync       keep a playing replay in step with the app's video  {"t": seconds, "rate": 1}
  POST /api/stop       stop a replay and go back to idling
  POST /api/settings   shift-light points and brightness  {"s1":8800,"s2":10000,"bright":0.15,"pattern":"fill|centre","per_gear":false,"gears":[1st,2nd,3rd,4th]}
  POST /api/test       sweep the lights so you can see they work
  GET  /api/logs       runs saved on the Pi;  GET /logs/<file>.csv  one run;  GET /logs.zip  all of them
  POST /api/log/start  start logging a run (the green button does the same);  POST /api/log/stop  stop (red button)
  GET  /api/runs       every logged run, ready for the app's Runs list;  POST /api/runs/delete  {"id": ...}
  GET  /api/notes      the paddock notebook;  POST /api/notes  {"name": run name, "note": {...}}

No car yet, so while idle it pretends to be a warm-up in the paddock: idling with the odd blip.
Later the idle/replay source gets swapped for the real CAN feed from the MBE 9A4.

Standard library only. For the lights it uses the `blinkt` library if it is installed,
otherwise drives the APA102 LEDs directly with gpiozero. Run with --no-leds to test without
any hardware (the lights are drawn in the terminal instead).
"""
import argparse, io, json, math, os, random, re, socket, sys, threading, time, zipfile
from datetime import datetime
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(HERE)                  # repo root, where index.html lives
SETTINGS_FILE = os.path.join(HERE, 'settings.json')
RUNS_DIR = os.path.join(HERE, 'runs')             # each logged run as JSON, for the app's Runs list
NOTES_FILE = os.path.join(HERE, 'notes.json')     # the paddock notebook
ONBOARD = json.load(open(os.path.join(HERE, 'onboard.json')))
N, DS = len(ONBOARD['T']), 5
LOG_DIR = os.path.join(HERE, 'logs')
USB_NET, HOTSPOT_NET = '10.55.0.', '10.42.0.'      # set up by setup-connectivity.sh
DEFAULTS = {'s1': 8800, 's2': 10000, 'bright': 0.15, 'pattern': 'fill', 'per_gear': False, 'gears': [10000, 10000, 10000, 10000]}  # from Andrew's onboard: he changes up at about 9,500-10,200

# ---------------------------------------------------------------- lights
GREEN, AMBER, RED = (0, 200, 40), (255, 150, 0), (255, 0, 0)
FLASH = (0, 90, 255)                                   # 'change now': a colour nothing else uses
COLOURS = [GREEN, GREEN, GREEN, AMBER, AMBER, AMBER, RED, RED]   # 8 pixels, left to right


class Lights:
    """Eight APA102 pixels. Tries the blinkt library, then gpiozero, else draws in the terminal."""
    DAT, CLK = 23, 24                              # Blinkt! pins (BCM numbering)

    def __init__(self, enabled=True, pins=None):
        self.kind = 'terminal'
        if pins:                                   # a strip wired to other pins (the CAN HAT (B) uses GPIO 24)
            self.DAT, self.CLK = pins
        self.px = [(0, 0, 0)] * 8
        self.last = None
        if not enabled:
            return
        try:
            if (self.DAT, self.CLK) != (23, 24):
                raise ImportError('the blinkt library only drives GPIO 23/24')
            import blinkt
            blinkt.set_clear_on_exit(True)
            self.blinkt, self.kind = blinkt, 'blinkt'
            return
        except Exception:
            pass
        try:
            import RPi.GPIO as GPIO                # fast and already on Raspberry Pi OS
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            GPIO.setup([self.DAT, self.CLK], GPIO.OUT, initial=0)
            self.gpio, self.kind = GPIO, 'rpi-gpio'
            return
        except Exception:
            pass
        try:
            from gpiozero import DigitalOutputDevice
            self.dat, self.clk = DigitalOutputDevice(self.DAT), DigitalOutputDevice(self.CLK)
            self.kind = 'gpiozero'
        except Exception as e:
            print(f'No LED driver found ({e}); drawing the lights in the terminal instead.', file=sys.stderr)

    def _byte(self, b):
        for i in range(7, -1, -1):
            self.dat.value = (b >> i) & 1
            self.clk.on(); self.clk.off()

    def _frame_rpigpio(self, px, bright):
        G, D, C = self.gpio, self.DAT, self.CLK
        out = G.output
        pins = (D, C)
        HI = ((0, 1), (1, 1))                      # (data, clock high) for a 0 bit and a 1 bit
        def byte(b):
            for i in range(7, -1, -1):
                out(pins, HI[(b >> i) & 1]); out(C, 0)
        out(D, 0)
        for _ in range(32):
            out(C, 1); out(C, 0)
        lvl = max(1, min(31, int(bright * 31)))
        for r, g, b in px:
            byte(0b11100000 | lvl); byte(b); byte(g); byte(r)
        out(D, 0)
        for _ in range(36):
            out(C, 1); out(C, 0)

    def show(self, px, bright):
        if px == self.last:
            return
        self.last = list(px)
        if self.kind == 'rpi-gpio':
            return self._frame_rpigpio(px, bright)
        if self.kind == 'blinkt':
            for i, (r, g, b) in enumerate(px):
                self.blinkt.set_pixel(i, r, g, b, bright)
            self.blinkt.show()
        elif self.kind == 'gpiozero':
            self.dat.off()
            for _ in range(32):                    # start frame
                self.clk.on(); self.clk.off()
            lvl = max(1, min(31, int(bright * 31)))
            for r, g, b in px:
                self._byte(0b11100000 | lvl); self._byte(b); self._byte(g); self._byte(r)
            self.dat.off()
            for _ in range(36):                    # end frame
                self.clk.on(); self.clk.off()
        else:
            blocks = ''.join('\x1b[38;2;%d;%d;%dm●' % c if c != (0, 0, 0) else '\x1b[38;2;60;60;60m○' for c in px)
            sys.stdout.write('\r  ' + blocks + '\x1b[0m ')
            sys.stdout.flush()

    def off(self):
        self.show([(0, 0, 0)] * 8, 0.1)
        if self.kind == 'rpi-gpio':
            try: self.gpio.cleanup()
            except Exception: pass


def shift_pixels(rpm, s, gear, flash_on, n=8):
    """The shift-light pattern (same rules as lightsFor() in the app). Fills green, amber, red, left to right or from
    both ends to the middle; all flash blue at the shift point, which can be set for each gear."""
    shift = s['s2']
    if s.get('per_gear') and 1 <= gear <= 4:
        shift = s['gears'][gear - 1]
    start = shift - (s['s2'] - s['s1'])
    if rpm >= shift:
        return [FLASH if flash_on else (0, 0, 0)] * n
    px = [(0, 0, 0)] * n
    if rpm < start:
        return px
    frac = (rpm - start) / (shift - start)
    col = lambda p: GREEN if p <= 0.4 else AMBER if p <= 0.75 else RED
    if s.get('pattern') == 'centre':
        half = (n + 1) // 2
        for j in range(min(half, int(frac * half) + 1)):
            px[j] = px[n - 1 - j] = col((j + 1) / half)
    else:
        for j in range(min(n, int(frac * n) + 1)):
            px[j] = col((j + 1) / n)
    return px


# ---------------------------------------------------------------- engine (the bit that will become CAN)
class Engine:
    def __init__(self, lights, settings):
        self.lights, self.s = lights, settings
        self.lock = threading.Lock()
        self.mode = 'idle'                         # idle | replay | test
        self.run = None
        self.water = 46.0
        self.state = {}
        self.finished_at = 0
        self.test_until = 0
        self.t0 = time.monotonic()
        self.log = None                            # the run being logged
        self.buttons = 'none'
        self.runs_rev = int(time.time())           # bumps whenever a run is saved or removed, so the app reloads its list
        self.message = ''                          # last thing worth telling the app ('Saved Demo run 3 · 37.12s')

    # ---- logging a run (green button / Start on the phone). No car yet, so the source is a demo run:
    # Andrew's onboard run with a bit of variety corner by corner. On the car this becomes the CAN feed.
    def start_log(self):
        with self.lock:
            if self.mode == 'logging':
                return False
            self.log = {'run': demo_run(), 'wall': time.monotonic(), 'hold': 1.5}
            self.mode, self.run, self.finished_at = 'logging', None, 0
            self.message = ''
            return True

    def stop_log(self):
        with self.lock:
            if self.mode != 'logging':
                return False
            lg, self.log, self.mode = self.log, None, 'idle'
        el = time.monotonic() - lg['wall'] - lg['hold']
        if el > 3:
            # stopped part way: keep the data as a log file, but only finished runs go in the Runs list
            r = lg['run']; i = int(self._at(r['t'], el))
            save_log({'name': 'stopped run', **{k: r[k][:i + 1] for k in ('t', 'rpm', 'gear', 'mph', 'thr')}})
            self.message = f'Stopped at {i * DS} m: kept as a log, not added to Runs'
        else:
            self.message = 'Run cancelled'
        return True

    # replays arrive from the app as arrays sampled every 5 m up the hill
    def start_replay(self, data):
        with self.lock:
            self.run = {k: data[k] for k in ('t', 'rpm', 'gear', 'mph', 'thr')}
            self.run['name'] = str(data.get('name', 'Run'))[:40]
            self.run['rate'] = max(0.0, min(4.0, float(data.get('rate', 1))))   # 0 = hold at the start until the video gets going
            self.run['start'] = float(data.get('start', 0))
            self.run['wall'] = time.monotonic()
            self.mode = 'replay'

    def sync(self, el, rate):
        """The app keeps us in step with the video it's playing: 'you should be at el seconds, going at rate'."""
        with self.lock:
            if self.mode == 'replay' and self.run:
                self.run['start'], self.run['wall'], self.run['rate'] = el, time.monotonic(), rate

    def stop(self):
        with self.lock:
            self.mode, self.run = 'idle', None

    def test(self):
        with self.lock:
            self.mode, self.test_until = 'test', time.monotonic() + 2.4

    def _at(self, arr_t, el):
        """Fractional index into the run for elapsed time el."""
        if el <= 0:
            return 0.0
        if el >= arr_t[-1]:
            return float(len(arr_t) - 1)
        lo, hi = 0, len(arr_t) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if arr_t[m] <= el: lo = m
            else: hi = m
        return lo + (el - arr_t[lo]) / (arr_t[hi] - arr_t[lo])

    def tick(self):
        now = time.monotonic()
        flash = int(now * 8) % 2 == 0
        s1, s2, br = self.s['s1'], self.s['s2'], self.s['bright']
        self.water = min(86.0, self.water + 0.012)
        with self.lock:
            mode, run = self.mode, self.run
        if mode == 'test':
            k = int((now - (self.test_until - 2.4)) / 0.12)
            if now > self.test_until:
                self.stop(); mode = 'idle'
            else:
                px = [COLOURS[i] if i <= k % 10 else (0, 0, 0) for i in range(8)] if k < 20 else [FLASH if flash else (0, 0, 0)] * 8
                self.lights.show(px, br)
                self.state = {'mode': 'test', 'runs': self.runs_rev}
                return
        if mode == 'logging':
            lg = self.log
            if lg is None:
                return
            r, el = lg['run'], now - lg['wall'] - lg['hold']
            if el < 0:
                # on the line: three white blinks, then go
                k = int((el + lg['hold']) / (lg['hold'] / 6))
                self.lights.show([(90, 90, 90) if k % 2 == 0 else (0, 0, 0)] * 8, br)
                self.state = {'mode': 'logging', 'el': 0, 'x': 0, 'rpm': 4800, 'gear': 1, 'mph': 0, 'thr': 0, 'dist': 0,
                              'water': round(self.water, 1), 'batt': 13.5, 'msg': self.message, 'runs': self.runs_rev}
                return
            if el >= r['t'][-1]:
                if not self.finished_at:
                    self.finished_at = now
                    self.message = save_run(r)
                    self.runs_rev += 1
                k = int((now - self.finished_at) * 10)
                self.lights.show([GREEN if (j + k) % 2 else (0, 0, 0) for j in range(8)], br)
                if now - self.finished_at > 1.6:
                    with self.lock:
                        self.mode, self.log, self.finished_at = 'idle', None, 0
                el = r['t'][-1]
            x = self._at(r['t'], el); i = min(N - 1, int(round(x)))
            rpm = int(r['rpm'][i])
            if not self.finished_at:
                self.lights.show(shift_pixels(rpm, self.s, int(r['gear'][i]), flash), br)
            self.state = {'mode': 'logging', 'el': round(el, 2), 'x': round(x, 2), 'dist': int(x * DS), 'rpm': rpm,
                          'gear': int(r['gear'][i]), 'mph': round(r['mph'][i], 1), 'thr': int(r['thr'][i]),
                          'water': round(self.water, 1), 'batt': 13.5, 'msg': self.message, 'runs': self.runs_rev}
            return
        if mode == 'replay':
            el = run['start'] + (now - run['wall']) * run['rate']
            x = self._at(run['t'], el)
            i = min(len(run['t']) - 1, int(round(x)))
            if el >= run['t'][-1]:
                # chequered flourish at the finish, then back to idle
                if not self.finished_at:
                    self.finished_at = now
                    save_log(run)
                k = int((now - self.finished_at) * 10)
                px = [GREEN if (j + k) % 2 else (0, 0, 0) for j in range(8)]
                self.lights.show(px, br)
                if now - self.finished_at > 1.6:
                    self.finished_at = 0; self.stop()
                rpm = 4200
            else:
                rpm = int(run['rpm'][i])
                self.lights.show(shift_pixels(rpm, self.s, int(run['gear'][i]), flash), br)
            self.state = {'mode': 'replay', 'run': run['name'], 'el': round(min(el, run['t'][-1]), 3), 'x': round(x, 3),
                          'rpm': rpm, 'gear': int(run['gear'][i]), 'mph': round(run['mph'][i], 1), 'thr': int(run['thr'][i]),
                          'water': round(self.water, 1), 'batt': 13.6, 'runs': self.runs_rev}
            return
        # idle: ticking over with the odd blip, one dim pixel breathing so you can see it's alive
        blip = (now - self.t0) % 9 > 8.0
        rpm = int(4200 + 1800 * math.sin((now % 1) * math.pi)) if blip else 1150 + random.randint(0, 80)
        px = shift_pixels(rpm, self.s, 0, flash)
        if not any(c != (0, 0, 0) for c in px):
            lvl = round((0.5 + 0.5 * math.sin(now * 1.6)) * 6) / 6
            px[0] = (0, int(30 + 90 * lvl), int(6 + 18 * lvl))
        self.lights.show(px, br)
        self.state = {'mode': 'idle', 'rpm': rpm, 'gear': 0, 'mph': 0, 'thr': 35 if blip else 0,
                      'water': round(self.water, 1), 'batt': round(13.6 + random.random() * 0.1, 2), 'air': 12,
                      'msg': self.message, 'runs': self.runs_rev}

    def loop(self):
        while True:
            try:
                self.tick()
            except Exception as e:                   # never let the lights loop die
                print('tick error:', e, file=sys.stderr)
            time.sleep(0.04 if self.mode != 'idle' else 0.12)


# ---------------------------------------------------------------- logged runs
def demo_run():
    """A believable run: Andrew's onboard run, a little quicker or slower corner by corner."""
    T, mph, gear, km = ONBOARD['T'], ONBOARD['mph'], ONBOARD['gear'], ONBOARD['km']
    knots = [0, 20, 65, 165, 230, 315, 405, 500, 595, 700, 880, 915]          # the start, the corners, the finish
    fk = [random.gauss(1, 0.05 if d <= 20 else 0.018) for d in knots]
    whole = random.gauss(0.985, 0.008)                                      # around his best (36.95s), sometimes better
    f = []
    for i in range(N):
        d = i * DS
        j = max(k for k in range(len(knots)) if knots[k] <= d) if d < 915 else len(knots) - 2
        a, b = knots[j], knots[min(j + 1, len(knots) - 1)]
        u = 0 if b == a else (d - a) / (b - a)
        u = 0.5 - 0.5 * math.cos(math.pi * u)                                 # smooth between corners
        f.append(max(0.9, min(1.12, (fk[j] * (1 - u) + fk[min(j + 1, len(fk) - 1)] * u) * whole)))
    t = [0.0]
    for i in range(1, N):
        t.append(t[-1] + (T[i] - T[i - 1]) * f[i])
    sp = [mph[i] / f[i] for i in range(N)]
    rpm = [max(4200, min(11000, round(sp[i] * 1000 / km[gear[i] - 1]))) for i in range(N)]
    thr = [100 if i == 0 or (i < N - 1 and sp[i + 1] > sp[i] + 0.15) else 0 if (i < N - 1 and sp[i + 1] < sp[i] - 0.15) else 45 for i in range(N)]
    return {'t': [round(x, 3) for x in t], 'mph': [round(x, 1) for x in sp], 'gear': list(gear), 'rpm': rpm, 'thr': thr}


def list_runs():
    out = []
    try:
        for n in sorted(os.listdir(RUNS_DIR)):
            if n.endswith('.json'):
                try:
                    with open(os.path.join(RUNS_DIR, n)) as f:
                        out.append(json.load(f))
                except (OSError, ValueError):
                    pass
    except FileNotFoundError:
        pass
    return out


def save_run(r):
    """Save a finished run for the Runs list. Returns a message for the app."""
    os.makedirs(RUNS_DIR, exist_ok=True)
    nums = [int(m.group(1)) for x in list_runs() for m in [re.match(r'Demo run (\d+)$', x.get('name', ''))] if m]
    num = max(nums, default=0) + 1
    now = datetime.now()
    T = [r['t'][ONBOARD['launch_i']], r['t'][ONBOARD['split_i']], r['t'][-1]]
    run = {'id': f'{now:%Y%m%d-%H%M%S}', 'name': f'Demo run {num}', 'day': 'Demo', 'when': now.isoformat(timespec='seconds'),
           'T': [round(x, 2) for x in T], **r, 'demo': True}
    tmp = os.path.join(RUNS_DIR, run['id'] + '.tmp')
    with open(tmp, 'w') as f:
        json.dump(run, f, separators=(',', ':'))
        f.flush(); os.fsync(f.fileno())                 # the car may be switched off at any moment
    os.replace(tmp, os.path.join(RUNS_DIR, run['id'] + '.json'))
    save_log({'name': run['name'], **r})
    return f"Saved {run['name']} · {T[2]:.2f}s"


def delete_run(rid):
    if not re.match(r'^[0-9]{8}-[0-9]{6}$', str(rid)):
        return False
    p = os.path.join(RUNS_DIR, rid + '.json')
    if os.path.isfile(p):
        os.remove(p); return True
    return False


def load_notes():
    try:
        with open(NOTES_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


NOTE_KEYS = {'fl', 'fr', 'rl', 'rr', 'weather', 'track', 'air', 'setup', 'felt', 't'}


def save_note(name, note):
    notes = load_notes()
    clean = {k: str(v)[:400] for k, v in note.items() if k in NOTE_KEYS} if isinstance(note, dict) else {}
    if any(clean.values()):
        notes[str(name)[:60]] = clean
    else:
        notes.pop(str(name)[:60], None)
    tmp = NOTES_FILE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(notes, f); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, NOTES_FILE)
    return notes


# ---------------------------------------------------------------- buttons
class Buttons:
    """Green = start a run, red = stop. Each wired from a GPIO pin to ground (internal pull-ups, no resistors)."""
    def __init__(self, engine, green, red):
        self.kind = 'none'
        acts = {green: engine.start_log, red: engine.stop_log}
        try:
            import RPi.GPIO as GPIO
            GPIO.setwarnings(False); GPIO.setmode(GPIO.BCM)
            for pin, act in acts.items():
                GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
                GPIO.add_event_detect(pin, GPIO.FALLING, callback=lambda ch, a=act: a(), bouncetime=300)
            self.kind = 'rpi-gpio'; return
        except Exception:
            pass
        try:
            from gpiozero import Button
            self._b = []
            for pin, act in acts.items():
                b = Button(pin, pull_up=True, bounce_time=0.05); b.when_pressed = act; self._b.append(b)
            self.kind = 'gpiozero'
        except Exception:
            pass


# ---------------------------------------------------------------- logs
# In the prototype the Pi "records" each replay it plays, so the download side can be shown.
# Once it's on the car, the CAN logger writes these files instead.
MEDIA = re.compile(r'^[A-Za-z0-9_-]{1,80}\.(mp4|jpg)$')
SAFE = re.compile(r'^[A-Za-z0-9_-]{1,80}\.csv$')


def save_log(run):
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        slug = re.sub(r'[^A-Za-z0-9]+', '-', run['name']).strip('-').lower() or 'run'
        name = f"{datetime.now():%Y-%m-%d_%H%M%S}_{slug}.csv"
        with open(os.path.join(LOG_DIR, name), 'w') as f:
            f.write('distance_m,time_s,speed_mph,rpm,gear,throttle\n')
            for i in range(len(run['t'])):
                f.write(f"{i*5},{run['t'][i]},{run['mph'][i]},{run['rpm'][i]},{run['gear'][i]},{run['thr'][i]}\n")
        files = sorted(os.listdir(LOG_DIR))
        for old in files[:-200]:                    # keep the newest 200
            os.remove(os.path.join(LOG_DIR, old))
    except Exception as e:
        print('could not save log:', e, file=sys.stderr)


def list_logs():
    try:
        out = []
        for n in sorted(os.listdir(LOG_DIR), reverse=True):
            if SAFE.match(n):
                st = os.stat(os.path.join(LOG_DIR, n))
                out.append({'name': n, 'size': st.st_size, 'time': int(st.st_mtime)})
        return out
    except FileNotFoundError:
        return []


def link_type(ip):
    if ip.startswith(USB_NET): return 'usb'
    if ip.startswith(HOTSPOT_NET): return 'hotspot'
    if ip in ('127.0.0.1', '::1'): return 'local'
    return 'wifi'


# ---------------------------------------------------------------- web
def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE) as f:
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except Exception:
        pass
    return s


def save_settings(s):
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(s, f)
    except Exception as e:
        print('could not save settings:', e, file=sys.stderr)


def make_handler(engine, settings, hostname):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=APP_DIR, **k)

        def log_message(self, *a):
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _file(self, data, ctype, name):
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Disposition', f'attachment; filename="{name}"')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self):
            n = int(self.headers.get('Content-Length') or 0)
            if n > 200_000:
                raise ValueError('too big')
            return json.loads(self.rfile.read(n) or b'{}')

        def _media(self, n):
            # iPhone Safari only plays video from servers that answer byte-range requests
            if not MEDIA.match(n):
                return self.send_error(404)
            fp = os.path.join(APP_DIR, 'media', n)
            if not os.path.isfile(fp):
                return self.send_error(404)
            size = os.path.getsize(fp)
            ctype = 'video/mp4' if n.endswith('.mp4') else 'image/jpeg'
            start, end = 0, size - 1
            m = re.match(r'bytes=(\d*)-(\d*)$', self.headers.get('Range') or '')
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2)))
                if start > end or start >= size:
                    self.send_response(416)
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            else:
                self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Length', str(end - start + 1))
            self.send_header('Cache-Control', 'max-age=86400')
            self.end_headers()
            if self.command == 'HEAD':
                return
            try:
                with open(fp, 'rb') as f:
                    f.seek(start)
                    left = end - start + 1
                    while left > 0:
                        chunk = f.read(min(65536, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            if self.path.startswith('/api/hello'):
                return self._json({'app': 'martini', 'host': hostname, 'lights': engine.lights.kind, 'buttons': engine.buttons,
                                   'via': link_type(self.client_address[0]), **settings})
            if self.path.startswith('/api/logs'):
                return self._json(list_logs())
            if self.path.startswith('/api/runs'):
                return self._json(list_runs())
            if self.path.startswith('/api/notes'):
                return self._json(load_notes())
            if self.path == '/logs.zip':
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
                    for l in list_logs():
                        z.write(os.path.join(LOG_DIR, l['name']), l['name'])
                return self._file(buf.getvalue(), 'application/zip', f'martini-logs-{datetime.now():%Y-%m-%d}.zip')
            if self.path.startswith('/logs/'):
                n = self.path[6:].split('?')[0]
                if not SAFE.match(n) or not os.path.isfile(os.path.join(LOG_DIR, n)):
                    return self.send_error(404)
                with open(os.path.join(LOG_DIR, n), 'rb') as f:
                    return self._file(f.read(), 'text/csv', n)
            if self.path.startswith('/api/events'):
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                try:
                    last, quiet = None, 0
                    while True:
                        st = engine.state
                        if st is not last or quiet > 20:     # a keep-alive every few seconds even if unchanged
                            self.wfile.write(b'data: ' + json.dumps(st).encode() + b'\n\n')
                            self.wfile.flush()
                            last, quiet = st, 0
                        else:
                            quiet += 1
                        time.sleep(0.1 if st.get('mode') in ('replay', 'logging') else 0.25)
                except (BrokenPipeError, ConnectionResetError):
                    return
            if self.path.startswith('/media/'):
                return self._media(self.path[7:].split('?')[0])
            if self.path.startswith('/pi/'):
                return self.send_error(404)       # keep the Pi's own files private
            return super().do_GET()

        def do_POST(self):
            try:
                data = self._body()
            except Exception:
                return self._json({'ok': False, 'error': 'bad request'}, 400)
            if self.path == '/api/replay':
                try:
                    n = len(data['t'])
                    assert 2 <= n <= 2000 and all(len(data[k]) == n for k in ('rpm', 'gear', 'mph', 'thr'))
                    engine.start_replay(data)
                except Exception:
                    return self._json({'ok': False, 'error': 'bad run'}, 400)
                return self._json({'ok': True})
            if self.path == '/api/sync':
                try:
                    el, rate = float(data['t']), float(data.get('rate', 1))
                    assert -5 <= el <= 600 and 0 <= rate <= 4
                except Exception:
                    return self._json({'ok': False, 'error': 'bad sync'}, 400)
                engine.sync(el, rate)
                return self._json({'ok': True})
            if self.path == '/api/stop':
                engine.stop(); return self._json({'ok': True})
            if self.path == '/api/log/start':
                return self._json({'ok': engine.start_log()})
            if self.path == '/api/log/stop':
                return self._json({'ok': engine.stop_log(), 'msg': engine.message})
            if self.path == '/api/runs/delete':
                ok = delete_run(data.get('id'))
                if ok:
                    engine.runs_rev += 1
                return self._json({'ok': ok})
            if self.path == '/api/notes':
                if not isinstance(data.get('note'), dict) or not data.get('name'):
                    return self._json({'ok': False, 'error': 'bad note'}, 400)
                save_note(data['name'], data['note'])
                return self._json({'ok': True})
            if self.path == '/api/test':
                engine.test(); return self._json({'ok': True})
            if self.path == '/api/settings':
                for k in ('s1', 's2', 'bright'):
                    if k in data:
                        try:
                            v = float(data[k])
                        except (TypeError, ValueError):
                            continue
                        settings[k] = max(0.02, min(1.0, v)) if k == 'bright' else int(max(3000, min(14000, v)))
                if settings['s2'] <= settings['s1'] + 200:
                    settings['s2'] = settings['s1'] + 200
                if data.get('pattern') in ('fill', 'centre'):
                    settings['pattern'] = data['pattern']
                if 'per_gear' in data:
                    settings['per_gear'] = bool(data['per_gear'])
                g = data.get('gears')
                if isinstance(g, list) and len(g) == 4:
                    try:
                        settings['gears'] = [int(max(3000, min(14000, float(x)))) for x in g]
                    except (TypeError, ValueError):
                        pass
                save_settings(settings)
                return self._json({'ok': True, **settings})
            return self._json({'ok': False, 'error': 'not found'}, 404)
    return H


def main():
    ap = argparse.ArgumentParser(description='Martini shift lights and live feed')
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--no-leds', action='store_true', help='no hardware: draw the lights in the terminal')
    ap.add_argument('--pins', default='23,24', help='light strip data,clock pins (BCM). Blinkt! is 23,24; '
                    'with the Waveshare CAN HAT (B) fitted use e.g. 5,6, as the HAT drives GPIO 24')
    ap.add_argument('--buttons', default='17,27', help="green (start) and red (stop) button pins (BCM), each wired to ground; 'off' for none")
    a = ap.parse_args()
    try:
        pins = tuple(int(x) for x in a.pins.split(','))
        assert len(pins) == 2
    except (ValueError, AssertionError):
        ap.error('--pins wants two numbers, e.g. --pins 5,6')
    settings = load_settings()
    lights = Lights(enabled=not a.no_leds, pins=pins)
    engine = Engine(lights, settings)
    engine.buttons = 'none'
    if a.buttons != 'off' and not a.no_leds:
        try:
            g, r = (int(x) for x in a.buttons.split(','))
            engine.buttons = Buttons(engine, g, r).kind
        except ValueError:
            ap.error('--buttons wants two numbers, e.g. --buttons 17,27, or off')
    host = socket.gethostname()
    threading.Thread(target=engine.loop, daemon=True).start()
    engine.test()                                  # hello sweep on start-up
    srv = ThreadingHTTPServer(('0.0.0.0', a.port), make_handler(engine, settings, host))
    srv.daemon_threads = True
    print(f'Martini on {host}: lights via {lights.kind}, buttons via {engine.buttons}. Open http://{host}.local:{a.port} on your phone.', file=sys.stderr)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        lights.off()


if __name__ == '__main__':
    main()
