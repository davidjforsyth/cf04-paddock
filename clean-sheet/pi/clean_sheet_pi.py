#!/usr/bin/env python3
"""Clean Sheet on the Pi: section runs for Jim's trials Beetle, with a motion sensor and two dash buttons.

Runs on a Raspberry Pi Zero 2 W, on its own or next to Martini on the same Pi (different port and pins).
Serves the Clean Sheet app at http://<pi>.local:8082 and talks to it over a small JSON API:

  GET  /api/hello        who am I, motion sensor and buttons, settings
  GET  /api/events       live state as Server-Sent Events (10 a second)
  POST /api/run/start    start a section run (the green button does the same)
  POST /api/run/stop     stop it (red button); the app then asks for the score
  POST /api/run/mark     mark this moment to look at later (hold red for 2 s)
  POST /api/section      {"name": "Simms"}  which section is next
  POST /api/score        {"id": run id, "r": "c" clean | "f" failed | marker 1-12 | "t" timed test}
  GET  /api/runs         every run saved on the Pi;  POST /api/runs/delete {"id": ...}
  POST /api/imu/level    learn which way is down (car on flat ground, standing still)
  POST /api/settings     {"imu_fwd": "auto" | "x+" | "x-" | "y+" | "y-"}

The motion sensor is bolted to the car, so it's set up once and stays right:
  * Level it: with the car on flat ground it learns which way is down (saved).
  * Forward: learnt by itself from the first pull-away after levelling (or set by hand in the app).
Steepness mixes the gyro with the accelerometer, so the car speeding up doesn't read as a steeper hill.

Standard library only. Board: any ST LSM6 (LSM6DS3TR-C, LSM6DSOX, LSM6DSO32, ISM330DHCX) on I2C,
the same one as Martini; both programs can read it at once.
"""
import argparse, json, math, os, random, re, socket, struct, sys, threading, time
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(HERE)                       # clean-sheet/, where index.html lives
SETTINGS_FILE = os.path.join(HERE, 'settings.json')
RUNS_DIR = os.path.join(HERE, 'runs')
DEFAULTS = {'imu_fwd': 'auto', 'imu_g0': None, 'imu_x2': False, 'imu_fwd_learnt': None, 'section': ''}
RUN_ID = re.compile(r'^[0-9]{8}-[0-9]{6}$')


def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE) as f:
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except (OSError, ValueError):
        pass
    return s


def save_settings(s):
    tmp = SETTINGS_FILE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(s, f, indent=1)
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, SETTINGS_FILE)


# ---------------------------------------------------------------- small vector helpers
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _norm(a): return math.sqrt(_dot(a, a))
def _unit(a):
    n = _norm(a) or 1.0
    return [a[0] / n, a[1] / n, a[2] / n]
def _cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def _flat(v, up):                                        # v with its up/down part taken off
    d = _dot(v, up)
    return [v[i] - up[i] * d for i in range(3)]


# ---------------------------------------------------------------- the run
class Car:
    """Holds the live state, the run being recorded and the run waiting for its score."""
    def __init__(self, settings):
        self.s = settings
        self.lock = threading.Lock()
        self.mode = 'idle'                               # idle | run | score
        self.t0 = 0.0
        self.samples, self.marks = [], []
        self.waiting = None                              # run id waiting for a score
        self.live = {'pitch': 0.0, 'bounce': 0.0, 'lon': 0.0, 'lat': 0.0, 'yaw': 0.0}
        self.motion = None
        self.buttons = 'none'
        self.learn = None                                # pull-away readings while learning forward

    def state(self):
        el = round(time.monotonic() - self.t0, 1) if self.mode == 'run' else None
        m = self.motion
        return {'mode': self.mode, 'el': el, 'section': self.s.get('section') or '', 'waiting': self.waiting,
                'marks': len(self.marks), **self.live,
                'level': bool(m and m.G), 'fwd': self.s.get('imu_fwd'), 'fwd_learnt': self.s.get('imu_fwd_learnt') is not None,
                'motion': m.kind if m else 'none'}

    def start(self):
        with self.lock:
            if self.mode == 'run':
                return
            self.mode, self.t0 = 'run', time.monotonic()
            self.samples, self.marks, self.waiting = [], [], None
            if self.motion and self.motion.G and self.s.get('imu_fwd') == 'auto' and not self.s.get('imu_fwd_learnt'):
                self.learn = []                          # use this pull-away to learn which way is forward

    def stop(self):
        with self.lock:
            if self.mode != 'run':
                return None
            el = time.monotonic() - self.t0
            rid = datetime.now().strftime('%Y%m%d-%H%M%S')
            run = {'id': rid, 'section': self.s.get('section') or 'Section', 'start': datetime.now().isoformat(timespec='seconds'),
                   'time': round(el, 1), 'r': None, 'marks': self.marks,
                   'cols': ['t', 'pitch', 'bounce', 'lon', 'lat', 'yaw'], 'rows': self.samples}
            save_run(run)
            self.mode, self.waiting = 'score', rid
            return rid

    def mark(self):
        with self.lock:
            if self.mode == 'run':
                self.marks.append(round(time.monotonic() - self.t0, 1))

    def score(self, rid, r):
        run = load_run(rid)
        if not run:
            return False
        run['r'] = r
        save_run(run)
        with self.lock:
            if self.waiting == rid:
                self.waiting, self.mode = None, 'idle'
        return True

    def sample(self):
        """10 times a second: keep a row while a run is going."""
        with self.lock:
            if self.mode == 'run':
                L = self.live
                self.samples.append([round(time.monotonic() - self.t0, 1), L['pitch'], L['bounce'], L['lon'], L['lat'], L['yaw']])
                if len(self.samples) > 6000:             # ten minutes: someone forgot to press red
                    self.samples = self.samples[-6000:]


# ---------------------------------------------------------------- runs on disk
def save_run(run):
    os.makedirs(RUNS_DIR, exist_ok=True)
    p = os.path.join(RUNS_DIR, run['id'] + '.json'); tmp = p + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(run, f, separators=(',', ':'))
        f.flush(); os.fsync(f.fileno())                  # the ignition may go off any second
    os.replace(tmp, p)


def load_run(rid):
    if not RUN_ID.match(str(rid)):
        return None
    try:
        with open(os.path.join(RUNS_DIR, rid + '.json')) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def list_runs():
    out = []
    if os.path.isdir(RUNS_DIR):
        for n in sorted(os.listdir(RUNS_DIR), reverse=True)[:200]:
            if n.endswith('.json'):
                r = load_run(n[:-5])
                if r:
                    out.append(r)
    return out


# ---------------------------------------------------------------- motion sensor
class Motion:
    kind = 'none'

    def __init__(self, car):
        self.car, self.s = car, car.s
        g0 = self.s.get('imu_g0')
        self.G = list(g0) if isinstance(g0, list) and len(g0) == 3 else None
        self.level_req = False
        self.pitch = 0.0
        self.bq = []                                     # recent up/down jolts for the bounce figure
        self.ascale_fix = 2.0 if self.s.get('imu_x2') else 1.0

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()
        return self

    def level(self):
        self.level_req = True

    def read(self):
        raise NotImplementedError

    def fwd(self, up):
        f = self.s.get('imu_fwd')
        if f == 'auto':
            f0 = self.s.get('imu_fwd_learnt') or [1, 0, 0]
        else:
            f0 = {'x+': (1, 0, 0), 'x-': (-1, 0, 0), 'y+': (0, 1, 0), 'y-': (0, -1, 0)}.get(f, (1, 0, 0))
        return _unit(_flat(list(f0), up))

    def _loop(self):
        buf, last = [], time.monotonic()
        while True:
            try:
                a, g = self.read()
            except Exception:
                time.sleep(0.5); continue
            a = [x * self.ascale_fix for x in a]
            if self.level_req:                           # one still second on flat ground
                buf.append((a, g))
                if len(buf) >= 100:
                    if max(abs(x) for _, gg in buf for x in gg) < 5:
                        G = [sum(v[0][i] for v in buf) / len(buf) for i in range(3)]
                        if 0.4 < _norm(G) < 0.6:         # an LSM6DSO32 reads half: its range is twice as wide
                            self.ascale_fix *= 2.0; G = [x * 2 for x in G]
                        self.s['imu_x2'] = self.ascale_fix > 1.5
                        self.G, self.pitch = G, 0.0
                        self.s['imu_g0'] = [round(x, 4) for x in G]
                        if self.s.get('imu_fwd') == 'auto':
                            self.s['imu_fwd_learnt'] = None   # re-mounted: learn forward again
                        save_settings(self.s)
                        self.level_req = False
                    buf = []
                time.sleep(0.01); continue
            now = time.monotonic(); dt = min(0.05, now - last); last = now
            self._process(a, g, dt)
            time.sleep(0.009)

    def _process(self, a, g, dt):
        if not self.G:
            return
        up = _unit(self.G)
        f = self.fwd(up)
        left = _cross(up, f)
        lin = [a[i] - self.G[i] for i in range(3)]       # what's left once gravity (as mounted) is taken off
        # Steepness: the gyro says how fast the nose is going up; the accelerometer says where "down" is.
        # Mostly gyro (smooth, ignores the car speeding up), nudged by the accelerometer so it never drifts.
        acc_pitch = math.degrees(math.atan2(_dot(a, f), max(1e-3, _dot(a, up))))
        rate = -_dot(g, left)                            # nose-up rate, °/s
        k = 0.005 if abs(_norm(a) - 1) < 0.08 else 0.0   # only trust the accelerometer when the car isn't speeding up
        self.pitch = (1 - k) * (self.pitch + rate * dt) + k * acc_pitch
        vert = _dot(lin, up)
        self.bq.append(vert * vert); self.bq = self.bq[-40:]          # last 0.4 s
        bounce = math.sqrt(sum(self.bq) / len(self.bq))
        L = self.car.live
        L.update(pitch=round(self.pitch, 1), bounce=round(bounce, 2), lon=round(_dot(lin, f), 2),
                 lat=round(_dot(lin, left), 2), yaw=round(_dot(g, up), 1))
        learn = self.car.learn
        if learn is not None and self.car.mode == 'run':
            h = _flat(lin, up)
            if _norm(h) > 0.12 and abs(_dot(g, up)) < 15:   # pulling away in a straight line
                learn.append(h)
            if len(learn) >= 40:                         # 0.4 s of clear pulling away
                fw = _unit([sum(v[i] for v in learn) for i in range(3)])
                self.s['imu_fwd_learnt'] = [round(x, 3) for x in fw]
                save_settings(self.s)
                self.car.learn = None


class Lsm6(Motion):
    """ST LSM6 family on I2C, read directly: no libraries. Same set-up as Martini, so they agree."""
    CHIPS = {0x69: 'LSM6DS3', 0x6A: 'LSM6DS3TR-C', 0x6B: 'ISM330DHCX', 0x6C: 'LSM6DSOX/DSO32'}

    def __init__(self, car, bus=1):
        super().__init__(car)
        import fcntl
        self.fd = None
        for addr in (0x6A, 0x6B):
            try:
                fd = os.open(f'/dev/i2c-{bus}', os.O_RDWR)
                fcntl.ioctl(fd, 0x0703, addr)            # I2C_SLAVE
                os.write(fd, bytes([0x0F])); who = os.read(fd, 1)[0]
                if who in self.CHIPS:
                    self.fd, self.kind = fd, f'{self.CHIPS[who]} at 0x{addr:02X}'
                    break
                os.close(fd)
            except OSError:
                pass
        if self.fd is None:
            raise OSError('no LSM6 motion sensor found')
        for reg, val in ((0x12, 0x44), (0x10, 0x44), (0x11, 0x4C)):   # 104 Hz, ±16 g, ±2000 °/s
            os.write(self.fd, bytes([reg, val]))
        self.ascale, self.gscale = 0.488e-3, 70e-3

    def read(self):
        os.write(self.fd, bytes([0x22]))
        gx, gy, gz, ax, ay, az = struct.unpack('<6h', os.read(self.fd, 12))
        s, k = self.ascale, self.gscale
        return (ax * s, ay * s, az * s), (gx * k, gy * k, gz * k)


class FakeMotion(Motion):
    """No board: sitting still, and during a run a made-up climb: pull away, the slope steepens to about
    1 in 2.5, the passenger bounces harder near the top."""
    def __init__(self, car):
        super().__init__(car)
        self.kind = 'pretend'
        self.ang = 0.0

    def read(self):
        n = lambda s=0.02: random.gauss(0, s)
        c = self.car
        el = (time.monotonic() - c.t0) if c.mode == 'run' else None
        target = 0.0 if el is None else min(22.0, el * 2.2)                 # degrees, nose up
        rate = max(-15, min(15, (target - self.ang) * 2))
        self.ang += rate * 0.01
        r = math.radians(self.ang)
        push = 0.3 if el is not None and el < 1.0 else 0.0                   # the pull-away
        jolt = (0.15 + min(el, 12) * 0.04) * math.sin(el * 11) if el is not None else 0.0
        a = [math.sin(r) + push + n(), n(), math.cos(r) + jolt + n()]        # mounted flat, x forward
        g = [n(1), -rate + n(1), n(1)]                                       # nose up = negative about y (left)
        return a, g


# ---------------------------------------------------------------- dash buttons
class Buttons:
    """Green = start a section run. Red = stop; hold red for 2 s = mark the moment.
    Each from a GPIO pin to ground (no resistors needed)."""
    def __init__(self, car, green, red):
        self.kind = 'none'
        try:
            import RPi.GPIO as GPIO
            GPIO.setwarnings(False); GPIO.setmode(GPIO.BCM)
            for pin in (green, red):
                GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

            def red_down(ch):
                t0 = time.monotonic()
                while GPIO.input(red) == 0 and time.monotonic() - t0 < 2:
                    time.sleep(0.02)
                car.mark() if time.monotonic() - t0 >= 2 else car.stop()
            GPIO.add_event_detect(green, GPIO.FALLING, callback=lambda ch: car.start(), bouncetime=300)
            GPIO.add_event_detect(red, GPIO.FALLING, callback=red_down, bouncetime=300)
            self.kind = 'rpi-gpio'; return
        except Exception:
            pass
        try:
            from gpiozero import Button
            gb = Button(green, pull_up=True, bounce_time=0.05); gb.when_pressed = car.start
            rb = Button(red, pull_up=True, bounce_time=0.05, hold_time=2)
            rb._held = False

            def held():
                rb._held = True; car.mark()

            def released():
                if not rb._held:
                    car.stop()
                rb._held = False
            rb.when_held, rb.when_released = held, released
            self._b = [gb, rb]
            self.kind = 'gpiozero'
        except Exception:
            pass


# ---------------------------------------------------------------- web
STATIC = {'/': 'index.html', '/index.html': 'index.html', '/manifest.webmanifest': 'manifest.webmanifest', '/sw.js': 'sw.js'}
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.webmanifest': 'application/manifest+json',
         '.png': 'image/png', '.svg': 'image/svg+xml', '.json': 'application/json'}
ICON = re.compile(r'^/icons/[A-Za-z0-9_-]{1,40}\.(png|svg)$')


def make_handler(car, host):
    class H(BaseHTTPRequestHandler):
        server_version = 'CleanSheet'

        def log_message(self, *a):
            pass

        def _json(self, obj, code=200):
            b = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json'); self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

        def _body(self):
            n = int(self.headers.get('Content-Length') or 0)
            if n > 65536:
                return None
            try:
                return json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return None

        def do_GET(self):
            p = self.path.split('?')[0]
            if p == '/api/hello':
                return self._json({'app': 'clean-sheet', 'host': host, 'buttons': car.buttons,
                                   'motion': car.motion.kind if car.motion else 'none', 'state': car.state()})
            if p == '/api/runs':
                return self._json(list_runs())
            if p == '/api/events':
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                try:
                    while True:
                        self.wfile.write(b'data: ' + json.dumps(car.state()).encode() + b'\n\n'); self.wfile.flush()
                        time.sleep(0.1)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    return
            f = STATIC.get(p) or (p[1:] if ICON.match(p) else None)
            if f:
                try:
                    with open(os.path.join(APP_DIR, f), 'rb') as fh:
                        b = fh.read()
                except OSError:
                    return self.send_error(404)
                self.send_response(200)
                self.send_header('Content-Type', TYPES.get(os.path.splitext(f)[1], 'application/octet-stream'))
                self.send_header('Cache-Control', 'no-cache'); self.send_header('Content-Length', str(len(b)))
                self.end_headers(); self.wfile.write(b); return
            self.send_error(404)

        def do_POST(self):
            p = self.path.split('?')[0]
            d = self._body()
            if d is None:
                return self._json({'error': 'bad request'}, 400)
            if p == '/api/run/start':
                car.start(); return self._json(car.state())
            if p == '/api/run/stop':
                car.stop(); return self._json(car.state())
            if p == '/api/run/mark':
                car.mark(); return self._json(car.state())
            if p == '/api/section':
                car.s['section'] = str(d.get('name', ''))[:60]; save_settings(car.s); return self._json(car.state())
            if p == '/api/score':
                r = d.get('r')
                ok = r in ('c', 'f', 't') or (isinstance(r, int) and not isinstance(r, bool) and 0 <= r <= 12)
                if not ok or not car.score(str(d.get('id', '')), r):
                    return self._json({'error': 'no such run or score'}, 400)
                return self._json(car.state())
            if p == '/api/runs/delete':
                r = load_run(str(d.get('id', '')))
                if r:
                    os.remove(os.path.join(RUNS_DIR, r['id'] + '.json'))
                return self._json({'ok': bool(r)})
            if p == '/api/imu/level':
                if not car.motion:
                    return self._json({'error': 'no motion sensor'}, 400)
                car.motion.level(); return self._json({'ok': True})
            if p == '/api/settings':
                f = d.get('imu_fwd')
                if f in ('auto', 'x+', 'x-', 'y+', 'y-'):
                    car.s['imu_fwd'] = f
                    if f == 'auto':
                        car.s['imu_fwd_learnt'] = None
                    save_settings(car.s)
                return self._json(car.state())
            self._json({'error': 'not found'}, 404)
    return H


def main():
    ap = argparse.ArgumentParser(description='Clean Sheet: section runs, motion sensor and dash buttons')
    ap.add_argument('--port', type=int, default=8082)
    ap.add_argument('--motion', default='auto', help='auto (find an LSM6 board on I2C), off, or fake (a made-up climb on each run)')
    ap.add_argument('--buttons', default='16,26', help="green (start) and red (stop) pins (BCM), each wired to ground; 'off' for none. "
                    "Martini uses 17,27, so these don't clash on a shared Pi")
    a = ap.parse_args()
    s = load_settings()
    car = Car(s)
    if a.motion == 'fake':
        car.motion = FakeMotion(car).start()
    elif a.motion == 'auto':
        try:
            car.motion = Lsm6(car).start()
        except Exception:
            car.motion = None
    if car.motion and not car.motion.G and a.motion == 'fake':
        car.motion.level()                               # the pretend board is always flat
    if a.buttons != 'off':
        try:
            gp, rp = (int(x) for x in a.buttons.split(','))
        except ValueError:
            ap.error('--buttons wants two numbers, e.g. --buttons 16,26, or off')
        car.buttons = Buttons(car, gp, rp).kind

    def sampler():
        while True:
            car.sample(); time.sleep(0.1)
    threading.Thread(target=sampler, daemon=True).start()
    host = socket.gethostname()
    srv = ThreadingHTTPServer(('0.0.0.0', a.port), make_handler(car, host))
    srv.daemon_threads = True
    print(f"Clean Sheet on {host}: buttons via {car.buttons}, motion sensor: {car.motion.kind if car.motion else 'none'}. "
          f"Open http://{host}.local:{a.port} on the phone.", file=sys.stderr)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
