# Clean Sheet

**Clean Sheet** is a data app for Jim Forsyth's VW Beetle in classic trials (MCC long-distance trials and club trials). The name is the trials word for a run with no marks lost.

**Try it:** <https://davidjforsyth.github.io/cf04-paddock/clean-sheet/>

<p align="center"><img src="docs/screens.png" alt="Clean Sheet: the splash, the live screen and the score sheet" width="100%"></p>

> **Where it's at:** a phone-only demo (December 2026). The score sheet and special test times are Jim's real **2022 Exeter Trial** result (car 200, Class 6, with Paul Coleman: Bronze, 11th). The speed, bounce and hill traces inside each section are made up until the phone, or later a Pi, records a real one.

## What it does

- **Live**: one tap at the start line, one when the car stops. Shows speed (GPS), bounce (the passenger's work, from the phone's motion sensor), how steep it is ("1 in 3"), the distance into the section and the time. Afterwards it asks for the result: **clean or failed** for MCC trials, or the **marker** the car stopped at (12 down to 1) for club trials. Special tests are timed. **Demo climb** plays a made-up climb through the screen.
- **Sections**: the score sheet for the event, and a replay of each section: the hill's shape, where the car stopped, and speed and bounce along the way.
- **Road**: the road book with the due time at each control and how early or late he is. It runs on a demo clock, or real UK time.
- **Notebook**: tyre pressures, passenger, ballast and notes for the car, plus notes for each section. Saved on the phone.

It works with no signal once it's added to the Home Screen (Safari, Share, Add to Home Screen).

## Phone sensors

Mount the phone upright, facing forward. Tap **Use phone sensors** (iPhone asks for motion and location permission), then **Level it** on flat ground so the steepness reads from zero. Nothing leaves the phone.

## The Pi in the car: motion sensor and dash buttons

A Pi Zero 2 W in the Beetle does the measuring, so the phone only has to show it. It can share the Zero 2 with Martini on the bench: Martini is on port 8080 and buttons 17/27, Clean Sheet on **port 8082** and buttons **16/26**.

- **Motion sensor**: the same small LSM6 board as Martini's, on the four I2C pins. Because it's bolted to the car it's set up once and stays right. Park on flat ground and tap **Level it** (Notebook tab). It then learns which way is forward by itself from the first pull-away, or you can set it by hand. Steepness mixes the gyro with the accelerometer, so the car speeding up doesn't read as a steeper hill.
- **Dash buttons**: **green starts a section run, red stops it**, and the phone then asks for the score (clean or fail, or the marker). Special tests are timed and scored automatically. **Hold red for 2 s** to mark a moment to look at later (it shows as a red dashed line on the run's chart). Big waterproof buttons suit gloves.
- **Runs** are saved on the Pi every tenth of a second (steepness, bounce, forward and sideways g, turning) and listed under **Logged on the Pi** on the Sections tab.

### Wiring

| From | To (Pi pin) |
|---|---|
| Motion sensor 3V3, GND, SDA, SCL | 3V3 (pin 1), GND (pin 9), GPIO 2 (pin 3), GPIO 3 (pin 5) |
| Green button | GPIO 16 (pin 36) and GND (pin 34) |
| Red button | GPIO 26 (pin 37) and GND (pin 39) |

No resistors needed: the Pi's own pull-ups are used. Different pins: `--buttons 5,6`.

### Installing on the Zero 2

```bash
sudo bash ~/martini/clean-sheet/pi/install.sh
```

It turns on I2C, installs the service and starts it. Then open `http://pizero2.local:8082` on the phone. From then on `update` keeps both Martini and Clean Sheet up to date.

To try it with no hardware: `python3 clean-sheet/pi/clean_sheet_pi.py --motion fake --buttons off` (every run is a made-up climb).

### API

`GET /api/hello`, `GET /api/events` (live, 10 a second), `POST /api/run/start`, `/api/run/stop`, `/api/run/mark`, `/api/section {"name"}`, `/api/score {"id","r"}`, `GET /api/runs`, `POST /api/runs/delete {"id"}`, `/api/imu/level`, `/api/settings {"imu_fwd"}`. Standard library only.

## Next steps

- **Engine data**: Jim's ECU is a VW **043 906 022 B** (made by Temic in Mexico): Digifant fuel injection for the 1600 ACD engine. Its black 3-pin plug in the engine bay, on the left, is the diagnostic socket, and it gives **live readings** as well as fault codes (VW's "measuring blocks": revs, throttle, engine temperature and so on). It talks VW's old K-line protocol (KW1281), a few updates a second, which is plenty for trials. Plan: a USB K-line cable ("KKL 409.1", FTDI chip) into the Pi's USB port, plus a home-made 3-wire lead to the 3-pin plug once Jim has found which pin is 12 V, earth and data. The ECU limits the engine to 5,000 rpm.
- **Power in the car**: a 12 V to 5 V USB converter (3 A) into the Pi's PWR port, after the ignition switch.
- **Real road book**: load the due times from the event's start pack.
- **Its own repo** once it grows: for now it's a folder in the Martini repo, so it shares GitHub Pages.

## Files

| File | What it is |
|---|---|
| `index.html` | The whole app: one page, no build step |
| `manifest.webmanifest`, `sw.js`, `icons/` | Home-screen app and the offline copy |
| `docs/` | The picture in this README |
| `pi/clean_sheet_pi.py` | The Pi service: motion sensor, dash buttons, runs (standard library only) |
| `pi/clean-sheet.service`, `pi/install.sh` | Starts it when the Pi boots |

Results: MCC 92nd Exeter Trial final results and entry list (2022).
