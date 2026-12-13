<p align="center">
  <img src="docs/banner.svg" alt="Martini: data, replays and shift lights for Andrew Forsyth's OMS CF04 hillclimb car" width="100%">
</p>

<p align="center">
  <a href="https://davidjforsyth.github.io/cf04-paddock/"><img alt="Try the live demo" src="https://img.shields.io/badge/try_it-live_demo-1E5B45?style=for-the-badge"></a>
  <img alt="Raspberry Pi Zero 2 W" src="https://img.shields.io/badge/Raspberry_Pi-Zero_2_W-C51A4A?style=for-the-badge&logo=raspberrypi&logoColor=white">
  <img alt="Python standard library only" src="https://img.shields.io/badge/Python-stdlib_only-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Status: prototype" src="https://img.shields.io/badge/status-prototype-F0953A?style=for-the-badge">
</p>

**Martini** is a home-built data system for Andrew Forsyth's **OMS CF04** single-seater (1400cc Suzuki Hayabusa engine, MBE 9A4 ECU), named after the last corner at **Wiscombe Park** before the finish.

A small Raspberry Pi in the car listens to the ECU, drives a row of **shift lights**, and records every run. In the paddock, a phone or laptop connects to it and Martini shows the run back: speed, RPM, gear and throttle up the hill, raced against a **ghost** of his best run, with the course guide's tips for each corner.

> **Where it's at:** the app and the Pi service work today on the bench (Pi Zero 2 W with a Blinkt! as the shift lights). Run times and splits are Andrew's real Wiscombe 2025 timings. Between them, every run follows the speed, revs and gears from **his onboard GoPro video**, until the Pi is logging from the car.

---

## Screens

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/img/intro.png" alt="Intro: the Wiscombe course draws itself in, then the Martini name slides in" width="200"><br><b>Intro</b><br><sub>The course draws in and the car runs the hill</sub></td>
    <td align="center" width="25%"><img src="docs/img/runs.png" alt="Runs: Andrew's four Wiscombe 2025 runs with launch and split times" width="200"><br><b>Runs</b><br><sub>Real launch, split and finish times</sub></td>
    <td align="center" width="25%"><img src="docs/img/replay.png" alt="Replay: Andrew's onboard video above the course map, with live speed, gear, RPM and gap" width="200"><br><b>Replay</b><br><sub>His onboard video follows the replay</sub></td>
    <td align="center" width="25%"><img src="docs/img/setup.png" alt="Setup: shift-light points, brightness, warnings and connection options" width="200"><br><b>Setup</b><br><sub>Shift points go straight to the lights</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/img/macbook.png" alt="Martini on a MacBook: the replay panel beside speed, time-gap, RPM and throttle charts" width="100%"><br>
  <sub>On a MacBook the replay sits beside the charts: watch the dot go round while every chart's cursor moves with it.</sub>
</p>

### What it does

| | |
|---|---|
| **Replays** | Play any run in real time (or ½× / 2×). Speed, gear, RPM, throttle and the gap to the ghost update as it goes, and a tip for that part of the hill appears underneath. |
| **Onboard video** | A run with a video shows it above the map, in step with the replay: scrub and it follows. Sound is off until you tap it. A run without one just shows the map with his position on the hill. His GoPro clip comes with the **Onboard video** run. |
| **His own video** | After a run, Andrew taps **Add his video for this run** and picks the GoPro clip. Martini listens to the engine, matches the revs to the run and lines the video up by itself. It stays on that phone or laptop and is never uploaded. |
| **Logging a run** | **Live** has big **Start run** and **Stop** buttons, and on the Pi a **green button starts** and a **red button stops**. At the finish it saves by itself and the run **appears in the Runs list** a moment later, on every phone linked to the Pi. Until it's on the car, a logged run is a demo: Andrew's onboard run, a bit quicker or slower corner by corner, played on the lights as if he were driving. |
| **Incidents** | **Hold the red button for 2 seconds**, or tap **Report incident** on Live, and Martini keeps the **black box**: the minute before and five seconds after (speed, revs, throttle, g-force, turning), with where on the hill it happened. With the motion sensor fitted it **marks impacts and spins by itself**. Each incident gets a page: what happened (spin, off, contact, mechanical, red flag), damage and notes. |
| **Where the time went** | Corner by corner against the ghost run: time gained (green) or lost (red) at the launch, Wis, Bunny's, the Gate, the Esses, Sawbench and Martini, with the slowest speed through each. Tap a corner to jump the replay there. |
| **Notebook** | One page for each run: tyre pressures, weather, air temperature, track, setup changes and how it felt. Kept on the phone and on the Pi. |
| **No signal needed** | Add it to the iPhone home screen from Safari and it keeps a copy, video included, so it works in the paddock with no signal. |
| **Dash** | A 5-inch, 800 × 480 race dash for above the steering wheel (the same size as AiM's MXS), playing any run: 10 shift lights, revs bar, huge gear, speed, run time, live gap to his best, Split 1, water and battery, and a strip showing where he is on the hill and what's next. Full screen on a laptop. |
| **Ghost run** | Pick any run to race against. The amber dot on the course map is the ghost; the green trail is this run. |
| **Best possible** | Adds up his best launch, best launch-to-Split 1 and best Split 1-to-finish: **36.46s**, 0.49s quicker than his best run (36.95s). |
| **Shift lights** | Green, amber, red, then all flashing **blue** at the shift point. In Setup: fill **left to right** or from **both ends to the middle** (easier to catch out of the corner of your eye: when the lights meet, change up), and one shift point for every gear or **one for each of 1st to 4th**. The Dash and the Pi's lights follow the same settings. On the Pi they run **in time with the replay and the video**: while a video plays it sets the pace, and the page nudges the Pi twice a second (allowing for the Wi-Fi delay), so the lights change as he changes gear on screen. |
| **Live** | Warm-up in the paddock: water temperature with a "Ready to run" signal, RPM, gear, battery, air temperature. |
| **Downloads** | Every run is saved on the Pi as a CSV file. Download one, or all of them as a zip, over Wi-Fi, the hotspot or a USB cable. |

### From Andrew's onboard video

<p align="center"><img src="docs/img/onboard-run.png" alt="Speed and revs from Andrew's onboard run up Wiscombe" width="100%"></p>

Andrew's GoPro run gave us the real shape of a run up Wiscombe:

- **Speed:** read off the GoPro's speed overlay ten times a second. He reaches about 94 mph on Wis Straight and 91 mph before Martini, and covers the 915 m in about 37.5 s, matching his timing sheets.
- **Revs:** a four-cylinder engine's note in Hz is its revs ÷ 30, so the sound gives the revs. He changes up at about **9,500–10,200 rpm**. The shift lights now default to starting at 8,800 and flashing at 10,000 to match.
- **Gears:** read off his own gear display on the nose. He only uses **1st to 4th**: 4th on the two fast straights (about 94 mph), 3rd through the Gate and the Esses, 2nd for Sawbench and Martini. His changes up line up with the drops in the engine note, at about 10,000 rpm.
- **Split 1:** his split times against the video put Split 1 at about 450 m, so the charts now show it there.
- **His car already has a gear indicator and a shift light** on the nose (and a row of LEDs on the wheel). If that unit reads the ECU's CAN broadcast, the 9A4 is already sending gear and revs, and the Pi can simply listen on the same wires.

These figures are worked out from video and sound, so treat them as a good guide rather than logged data.

### Adding his video after a run

1. Copy the clip from the GoPro to the phone (the GoPro Quik app) or the laptop.
2. In **Runs**, pick the run, then tap **Add his video for this run** and choose the clip.
3. Martini listens to the engine note (revs ÷ 30 gives the note in Hz), works out the revs through the clip, and slides it along the run's revs until they line up. It takes a few seconds, and tells you where he crosses the line in the video.
4. Press play: the video now runs with the replay. If it's a fraction out, use **−0.1s / +0.1s**.

Everything happens in the browser: the Pi Zero is far too small for video, and nothing gets uploaded. The video is kept on that phone or laptop for next time (**Remove** takes it off). A long 4K clip can be too big for a phone to listen to; a shorter clip or the laptop is fine. Tested on his Wiscombe clip: it found the start within 0.2 s, on the full 75 MB original and on the cut-down copy.

Once the Pi is logging from the car, the match will be against his real revs for that run. Later the page could also read the GPS that GoPro hides inside its original files, as a second way to line things up.

---

## How it works

<p align="center"><img src="docs/how-it-works.svg" alt="How Martini works" width="100%"></p>

1. The **MBE 9A4** broadcasts its live data on the car's CAN bus at 500 kbit/s. The channels are set in MBE's Easimap software.
2. The **Pi Zero 2 W** listens on a CAN board (listen-only, so it can never interfere with the ECU), drives the shift lights and saves each run.
3. **Martini** (one web page, no app store) is served by the Pi. Open it on a phone or laptop over home Wi-Fi, the Pi's own **Martini-CF04** hotspot, or a USB cable.

| Connection | When | Open |
|---|---|---|
| Home Wi-Fi | At home, or any Wi-Fi saved on the Pi | `http://pizero2.local:8080` |
| Martini hotspot | Anywhere else: comes on by itself when no saved Wi-Fi is found | join **Martini-CF04**, then `http://10.42.0.1:8080` |
| USB cable | Phone or laptop into the Pi's data port | `http://10.55.0.1:8080` |

---

## Hardware

Prices checked **6 December 2026**, including VAT, mostly from The Pi Hut, Waveshare, SK Pang, Sealey and PriceSpy. They change, so treat them as a guide. *Est.* means an estimate for a generic part.

### Option A: bench demo (breadboard, no soldering)

| Part | Notes | Price |
|---|---|---:|
| Raspberry Pi Zero 2 W (with header), Blinkt!, green and red buttons, breadboard, jumper wires, Mini Black HAT Hack3r kit | Already got | ~~owned~~ |
| **Adafruit LSM6DS3TR-C** motion sensor (STEMMA QT) | Impacts and spins. The LSM6DSOX (£11.40) works the same | £9.60 |
| **STEMMA QT to male jumper lead** | Plugs the sensor straight into the breadboard, so its header pins don't need soldering | £0.80 |
| **USB-C (female) to micro-USB (male) adapter**, data/OTG (Goobay 55553 or similar) | Into the Zero's **USB** port (not PWR), so any USB-C cable connects a phone or laptop. Charge-only ones won't work | *est.* £3–5 |
| *Optional now:* **Waveshare Isolated RS485 CAN HAT (B)** | Needed for the car. On the bench it can only check itself (there's no car to listen to). It covers the Pi's pins, so with it fitted everything else goes through the Hack3r | £21.20 |
| **New spend** | | **≈ £14–15**, or **≈ £35–37** with the CAN board |

**No-solder bench wiring (without the Hack3r):** use female-to-male jumpers from the Pi's pins.
- **Blinkt!** (the male ends push into its sockets): 5V pin 2 → Blinkt pin 2, GND pin 6 → Blinkt pin 6, **GPIO 5** (pin 29) → Blinkt pin 16 (data), **GPIO 6** (pin 31) → Blinkt pin 18 (clock). Start Martini with `--pins 5,6`. Using 5 and 6 instead of the Blinkt!'s usual 23 and 24 means it won't clash with the CAN board later.
- **Buttons:** green GPIO 17 (pin 11) and red GPIO 27 (pin 13), each to GND (pin 9 or 14) through the breadboard.
- **Sensor:** red → 3.3V (pin 1), black → GND, blue (SDA) → GPIO 2 (pin 3), yellow (SCL) → GPIO 3 (pin 5).

**With the CAN board:** it sits on the Hack3r's HAT socket and the Hack3r's labelled pins take the jumpers above. The Hack3r kit needs its headers soldered (straightforward through-hole, about an evening); or the assembled one is £13.20.

### Option B: in the car, the Pi does everything ⭐ recommended

| Part | Choice | Price |
|---|---|---:|
| Raspberry Pi Zero 2 W | Already got (needs header pins) | ~~£14.40~~ |
| **CAN board** | **Waveshare Isolated RS485 CAN HAT (B)**: takes 8–28V straight from the car and powers the Pi, isolated, fused, surge protection | **£20.30** |
| | *or* Waveshare RS485 CAN HAT: cheapest board, but needs the 5V converter below | £13.50 |
| | *or* SK Pang PiCAN FD Zero with 1A SMPS: Pi Zero-sized, 6–20V in (sold out when checked) | £58.68 |
| 5V converter | Pololu D24V22F5 (only with the cheapest CAN board) | £18.20 |
| Safe shutdown | Read-only SD card set-up: free. *Or* Waveshare UPS HAT (C), a small battery that lets the Pi shut down cleanly when the ignition goes off | £0 / £23.10 |
| Car plug | 4-way Superseal to mate with the car's socket. SBD's sheet gives the RS parts for this "adaptor half": receptacle housing **314-1211**, male tabs (0.35–0.5mm² wire) **314-1312**, wire seals **314-1176**. A generic 4-way Superseal kit also fits | £2–10 |
| Shift-light LEDs | APA102 / SK9822 strip, 1m at 60 per metre (cut 8–10 off, plenty of spares) | £14.40 |
| Light bar | Aluminium channel with diffuser | *est.* £6 |
| Enclosure | Small sealed (IP65) box, rubber mounts | *est.* £10 |
| Fuse and wiring | Inline fuse holder, 2A fuse, automotive wire, heat-shrink | *est.* £8 |
| SD card | SanDisk High Endurance 32GB | £10 |
| **Total** | Recommended board, read-only SD | **≈ £75** |
| | With the UPS HAT | **≈ £100** |

> The cheapest CAN board works out *more* expensive once you add the converter it needs, so the isolated board (B) is both the safest and the best value.

#### Fitting the CAN HAT (B)

- **Power and CAN from the car's plug:** pin 1 (12V, ignition) and pin 2 (ground) go to the HAT's 8–28V screw terminal, which powers the Pi too. Pin 4 (CAN High) goes to H and pin 3 (CAN Low) to L.
- **Take the 120Ω jumper off.** The car's CAN bus is already terminated at each end; the Pi is just listening in the middle.
- **On the Pi**, add to `/boot/firmware/config.txt` (Waveshare's settings), then reboot:
  ```
  dtparam=spi=on
  dtoverlay=mcp2515-can0,oscillator=16000000,interrupt=25,spimaxfrequency=1000000
  ```
  Then the car's data appears as `can0` at 500 kbit/s. Martini will open it listen-only, so it can never send anything to the ECU.
- **The Blinkt! and this HAT clash on GPIO 24** (the HAT's RS485 chip drives it). So don't fit both at once: the bench demo is Blinkt! only. In the car, wire the light strip to two other pins and start Martini with `--pins 5,6`.
- The HAT is a full-size board (65 × 56.5 mm), so it overhangs the Zero. Fine in a box, and it needs the Zero to have header pins.

### Option C: race-ready, two boxes and GPS

Everything in **Option B**, plus:

| Part | Why | Price |
|---|---|---:|
| Waveshare RP2350-CAN board | Runs the shift lights on its own: instant on, no SD card, doesn't care when the power's cut. The Pi becomes the logger and Wi-Fi box | £9.60 |
| 5V converter for it | Pololu D24V10F5, 1A | £12.50 |
| 10Hz GPS | Adafruit Ultimate GPS PA1616D, *or* u-blox MAX-M10S breakout. True speed and position, lines runs up properly | £28.80 |
| GPS antenna | Active patch antenna | *est.* £10 |
| Motion sensor | 6-axis accelerometer/gyro on I²C: braking and cornering forces | *est.* £12 |
| Small screen (optional) | Pimoroni Display HAT Mini, 2" IPS (needs tweaks on current Pi OS) | £18.90 |
| **Total** | Option B + all of the above | **≈ £150–£190** |

---

## Wiring

<p align="center"><img src="docs/wiring.svg" alt="Wiring diagram" width="100%"></p>

- **One plug for power and data.** SBD's *9A4/9A8/992 CAN Interface Wiring* sheet (November 2013, confirmed by Andrew) uses a 4-way Superseal: **1** 12V ignition, **2** power ground, **3** CAN low (ECU pin 8), **4** CAN high (ECU pin 9). The car side is the *engine harness half* (tab housing); our lead is the *adaptor half* (receptacle housing 314-1211, tabs 314-1312, seals 314-1176 from RS). Check every pin with a meter before connecting anything.
- **Fuse** the 12V feed (2A) close to the plug.
- **Listen-only:** the CAN board is set never to transmit, so the Pi can't upset the ECU.
- **Start and stop buttons** (the green and red clicky buttons): each wired between a GPIO pin and ground, no resistors needed. **Green → GPIO 17** (physical pin 11), **red → GPIO 27** (pin 13), both to a **ground** (pin 9 or 14). The CAN board and the Blinkt! don't use these pins. The Blinkt! covers the header, so solder to the pads underneath or use a stacking header. Different pins: start Martini with `--buttons 22,23`; none: `--buttons off`.
- **Solder** the joints and **rubber-mount** the box. A single-seater shakes everything.
- Ask the **scrutineer** before the first event: extra electrics need to be secure and fused.

---

## Try it

**In a browser, no hardware:** **[davidjforsyth.github.io/cf04-paddock](https://davidjforsyth.github.io/cf04-paddock/)** (demo mode). Add it to the iPhone home screen from Safari's share menu.

**On a Pi Zero 2 W with a Blinkt!:**

```bash
sudo apt install -y git python3-gpiozero
git clone https://github.com/davidjforsyth/cf04-paddock ~/martini
python3 ~/martini/pi/martini_pi.py            # lights sweep, then open http://pizero2.local:8080
```

Already running the Inky dashboard on that Zero 2? `sudo bash ~/martini/pi/switch-to-martini.sh` mothballs it (nothing deleted) and starts Martini on boot; `switch-to-inky.sh` puts it back.

Full set-up (start on boot, hotspot, USB cable, saving another Wi-Fi such as a relative's) is in **[pi/README.md](pi/README.md)**.

---

## What's in here

| File | What it is |
|---|---|
| [`index.html`](index.html) | The whole Martini app: one page, no build step |
| [`manifest.webmanifest`](manifest.webmanifest), [`sw.js`](sw.js), [`icons/`](icons) | Home-screen app and the offline copy |
| [`media/`](media) | Andrew's onboard clip (cut down to 5 MB for phones) and its poster frame |
| [`pi/martini_pi.py`](pi/martini_pi.py) | The Pi service: shift lights, live feed, replays, settings, run logs (Python standard library only) |
| [`pi/onboard.json`](pi/onboard.json) | Andrew's onboard run every 5 m (speed, gear), which the demo runs vary |
| [`pi/setup-connectivity.sh`](pi/setup-connectivity.sh) | Adds the Martini hotspot and the USB-cable network |
| [`pi/add-wifi.sh`](pi/add-wifi.sh) | Saves another Wi-Fi network ahead of time |
| [`pi/martini.service`](pi/martini.service) | Starts Martini when the Pi boots |
| [`pi/update.sh`](pi/update.sh) | The `update` command on the Pi: pull, check, restart, and put the old version back if anything goes wrong |
| [`pi/switch-to-martini.sh`](pi/switch-to-martini.sh), [`pi/switch-to-inky.sh`](pi/switch-to-inky.sh) | Swap the Zero 2 between Martini and the Inky dashboard without losing either |
| [`docs/`](docs/) | The pictures in this README |
| [`clean-sheet/`](clean-sheet/) | **Clean Sheet**, the sister app for Jim's trials Beetle ([try it](https://davidjforsyth.github.io/cf04-paddock/clean-sheet/)) |

### The dash: a screen above the steering wheel

<p align="center"><img src="docs/img/dash.png" alt="The Martini dash: shift lights, revs bar, gear 3, 65 mph, 6.43 s, 0.23 s up on his best" width="100%"></p>

The **Dash** tab is the design, playing his real run: open it, pick a run, press play. It's drawn at 800 × 480, the size of a 5-inch race dash, so the same layout can go on a real screen. White on black for contrast, the biggest things (gear, speed, gap) readable at a glance, and anything that isn't needed stays dark.

| Screen | What it is | Price |
|---|---|---:|
| **Newhaven NHD-5.0-HDMI-N-RSXP** ⭐ | 5", 800 × 480, **1,100 nits** (brighter than AiM's 700), sunlight readable, HDMI, mounting holes, −20 to 70°C. Plugs into the Zero 2's mini-HDMI | $74.75 (US) |
| Orient Display 5" HDMI | 800 × 480, 1,000 nits, touch | $61.19 (US) |
| Waveshare ESP32-S3-Touch-LCD-5 | Screen with its own chip and **CAN built in**, runs off 7–36V. Cheapest all-in-one, but only 550 nits, so it may wash out in sun: good for a first prototype | $37–40 |

- With the Pi, the dash would be drawn by a small Python program (not a web browser: the Zero 2 hasn't the memory). 10 RGB LEDs in a strip across the top do the shift lights, like the AiM.
- It needs a housing with a little sun hood, anti-glare film and foam mounts. A 3D-printed case would do.
- His existing shift light and gear display can stay as they are, or be replaced by this.
- **Andrew's choice:** a separate LED strip up in his line of sight (on the scuttle, about where the gear digit sits), rather than the lights on his current unit down by the wheel. 10 bright APA102 LEDs at 144 per metre (about 7 cm), in a slim channel with a diffuser, on GPIO 5/6 (`--pins 5,6`) with a 74AHCT125 to lift the signal to 5V over the 1–1.5 m of cable.

### The motion sensor (accelerometer and gyro)

Any of these small boards from the ST **LSM6** family works, and Martini finds it by itself (no extra software):

| Board | Range | Price |
|---|---|---:|
| **Adafruit LSM6DSOX** ⭐ (ADA4438) | ±16 g, ±2000 °/s | £11.40 |
| Adafruit LSM6DS3TR-C (ADA4503) | ±16 g, ±2000 °/s | £9.60 |
| Adafruit LSM6DSO32 (ADA4692) | **±32 g**, ±2000 °/s: measures a big crash without topping out | about $12.50 |

- **Wiring (I²C, four wires):** VIN → 3.3V (pin 1), GND → ground (pin 9), SDA → GPIO 2 (pin 3), SCL → GPIO 3 (pin 5). A STEMMA QT to female-socket lead saves soldering. These pins are free alongside the CAN board, the buttons and the gear-sensor ADC.
- **Mounting:** bolted firmly to the chassis, flat, near the middle of the car, not on anything that flexes. In Setup, say which printed arrow points forward, then **Level it** with the car still (once is enough).
- **What it marks:** an **impact** above 5 g for 20 ms, or a **spin** above 120 °/s for 0.3 s. Sawbench, the tightest hairpin, turns the car at about 50 °/s, so normal driving won't set it off. Both limits can be changed in Setup. It watches during runs only, unless you set it to all the time.
- Later, the same board can show cornering and braking g in the replays.

### Power and start-up (switched off on the start line)

Cars sit in the queue and on the line with the engine off, so Martini has to cope with being switched off and on, from a small motorbike battery.

- **Power draw is tiny next to the starter motor.** Pi Zero 2 W + CAN board + 10 LEDs ≈ 1–1.5 W, about 0.1 A from 12V. A bright 5" dash screen adds 4–5 W (*est.*), about 0.5 A. A 20-minute wait costs under 1% of a 5 Ah battery without the screen, about 3% with it. Left on all day it would flatten one, so it goes on the **ignition feed** (pin 1 of the CAN plug), never a permanent one.
- **Start-up time is the real question.** A stock Raspberry Pi OS boot on a Zero 2 W is about 12 seconds before Martini even starts; trimmed hard, people have got it to 3.5. Aim: lights working within about 5–8 s of ignition on. If that's not quick enough, a small microcontroller (Option C) runs the shift lights in under a second while the Pi catches up.
- **Cranking dips the voltage.** A small battery turning a Hayabusa over can drop below the CAN board's 8V minimum, and the Pi would restart just as he's about to go. Fix: a hold-up capacitor or a converter that keeps working down to about 6V.
- **Switching off without shutting down** risks the SD card. Fix: run the system read-only and save logs carefully, or a small supercapacitor backup (*est.* £20–30) that gives the Pi a few seconds to shut down tidily.
- To measure the start-up time now: `ssh pizero2 'systemd-analyze; systemctl show martini -p ActiveEnterTimestampMonotonic'`

### Reading the gear (alongside his Geartronics)

His gear display is Geartronics, reading the standard Hayabusa gear position sensor on the gearbox. The 9A4 can't see that sensor, so Martini reads it itself: it **listens to the same wire** and never sends anything back, so the Geartronics carries on exactly as it is.

| Part | Why | Price |
|---|---|---:|
| ADS1115 16-bit ADC board | Turns the sensor's voltage into a number the Pi can read. Uses I²C (pins 2 and 3), free alongside the CAN board | £10.10 |
| 100k + 150k resistors, 100nF capacitor | Bring 0–5V down to 0–3V for the ADC and smooth out noise. Draws almost nothing, so the Geartronics won't notice | *est.* £2 |
| Y-lead with plugs to match the sensor loom | Taps signal and ground without cutting his wiring. Plug type to confirm from a photo | *est.* £8–15 |
| 3-core screened cable, 2 m | From the gearbox to the Pi's box, away from the ignition leads | *est.* £5 |
| **Total** | | **≈ £25–35** |

- The sensor: pink = gear signal, black/white = ground, blue = neutral (goes to ground in neutral). Martini needs pink and black/white; blue is a handy extra for "N".
- Each gear gives its own voltage, so Setup gets a **learn the gears** step: select a gear, tap Learn, next gear. The same idea as setting up the Geartronics.
- If there's a wheel-speed sensor on the 9A4 (or GPS later), Martini can also work the gear out from speed and revs as a backup. Good under full throttle, less good out of the hairpins.

### Ideas for later: a small screen

Andrew's car already has a shift light and a gear display, so those stay as future options. A small screen could add what they can't: water temperature and a **Ready to run** sign in the paddock, a warning on the hill only if something's wrong, and the run time, gap to his best and peak water temperature over the line.

| Screen | Why | Price |
|---|---|---:|
| **Adafruit SHARP Memory Display 2.7" (400 × 240)** ⭐ | Reflective, like e-paper but refreshes like an LCD: readable in sunshine, tiny power. Black on grey. Joins the CAN board's SPI bus on its own chip-select (GPIO 7), so no clash | £43.20 |
| Pimoroni 1.12" mono OLED (128 × 128, I²C) | Cheap, bright and sharp in the shade, but small (20 mm square) and washes out in sun. Uses the I²C pins, which are free | £17.40 |

- **Where it goes matters more than which screen.** On top of the box behind his seat, he can't see it. Either the box goes where he can see it, or the screen sits on the dash with a short cable (under about 30 cm for SPI). Further than that, Option C's little RP2350-CAN board can sit by the screen and read the CAN bus itself.
- What it can show depends on what the 9A4 broadcasts (water, battery, air temperature, throttle, revs, gear). There are no oil sensors on the car.
- Mount it on foam: hillclimb cars shake.

## Next steps

- [x] Check the car's CAN socket pinout (SBD's wiring sheet)
- [x] His gear indicator and rev lights are **Geartronics**, reading the standard Hayabusa gear position sensor. That sensor isn't wired to the 9A4, so the gear isn't on the CAN bus
- [ ] Read the gear sensor ourselves: tap its signal wire (pink on Suzuki looms) and ground, through a 100k/150k divider into an **ADS1115** ADC board (£10.10, I²C on pins 2 and 3, so no clash with the CAN board). It draws next to nothing, so the Geartronics display won't notice. Then a "learn the gears" step in Setup, one gear at a time, like Geartronics' own set-up
- [ ] See what the 9A4 is already broadcasting (Easimap)
- [ ] Decode the stream: RPM, gear, water temperature, throttle, battery
- [x] Start and stop logging from the phone or the green and red buttons; runs appear in the list by themselves
- [ ] Swap the demo source in `martini_pi.py` for the real CAN feed, so the runs it logs are real
- [x] Incidents: red-button hold, Report incident, black box, automatic impact and spin detection
- [ ] Fit the motion sensor and check the limits on a real run
- [ ] Bright shift-light bar for the cockpit
- [ ] GPS, so replays line up with the real distance up the hill
- [ ] Confirm the Split 1 position (about 450 m from his onboard video)

## Also in here: Clean Sheet

[Clean Sheet](clean-sheet/) is a sister app for Jim Forsyth's VW Beetle in classic trials: section scoring (clean or fail, or the marker he stopped at), replays of each section, the road book with due times, and a notebook. It's a phone-only demo for now, using Jim's real 2022 Exeter Trial result. [Try it](https://davidjforsyth.github.io/cf04-paddock/clean-sheet/).

## Credits

- Timings: Andrew's official Wiscombe Park 2025 results (Class E2).
- Onboard video: Andrew's own GoPro run up Wiscombe.
- Course shape traced from the *Speedscene* "Drive it: Wiscombe Park Hillclimb" map; the corner tips in the replay are written in our own words from that guide.
- Connector pinout from SBD Motorsport's MBE 9A-series CAN wiring sheet.
- Built by David Forsyth, for his brother.
