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

## Next steps

- **Engine data**: Jim's ECU is a VW **043 906 022 B** (made by Temic in Mexico): Digifant fuel injection for the 1600 ACD engine. Its black 3-pin plug in the engine bay, on the left, is the diagnostic socket, and it gives **live readings** as well as fault codes (VW's "measuring blocks": revs, throttle, engine temperature and so on). It talks VW's old K-line protocol (KW1281), a few updates a second, which is plenty for trials. Plan: a cheap USB K-line cable ("VAG KKL 409.1") into the Pi, plus an adapter to the 3-pin plug. Check which pin is which with a meter (or buy the adapter) before connecting anything. The ECU limits the engine to 5,000 rpm.
- **The Pi**: run Clean Sheet on the same Pi Zero 2 W as Martini (both on the bench for now), then on its own Pi in the Beetle with GPS and the motion sensor.
- **Real road book**: load the due times from the event's start pack.
- **Its own repo** once it grows: for now it's a folder in the Martini repo, so it shares GitHub Pages.

## Files

| File | What it is |
|---|---|
| `index.html` | The whole app: one page, no build step |
| `manifest.webmanifest`, `sw.js`, `icons/` | Home-screen app and the offline copy |
| `docs/` | The picture in this README |

Results: MCC 92nd Exeter Trial final results and entry list (2022).
