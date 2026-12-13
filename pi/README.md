# Martini on the Pi Zero 2 with a Blinkt!

A working stand-in for the in-car box. The Pi Zero 2 W runs a small Python service that:

- drives a Pimoroni **Blinkt!** (8 LEDs) as the **shift lights**: 3 green, 3 amber, 2 red, then all flashing red at the shift point
- serves the **Martini** app at `http://pizero2.local:8080`
- sends the app a live feed (about 20 updates a second)
- plays any replay you start in the app, so the lights run **in time with the replay on the phone**, then finish with a chequered flash
- takes the shift points and brightness from the app's Setup screen, and saves them on the Pi

With no car connected it pretends to be warming up in the paddock: idling with the odd blip, and one green LED gently breathing so you can see it's alive. Later the pretend engine gets swapped for the real CAN feed from the MBE 9A4.

## Already got the Inky dashboard on the Zero 2? (quickest way)

The Zero 2 runs Raspberry Pi OS **Legacy** for the Inky dashboard, and Martini runs fine on it as it is: no new card needed. In Termius:

```
ssh davidjforsyth@pizero2.local
sudo apt install -y git
git clone https://github.com/davidjforsyth/cf04-paddock ~/martini
sudo bash ~/martini/pi/switch-to-martini.sh
sudo shutdown -h now
```

Then take the Inky pHAT off, fit the Blinkt!, and power on. The lights sweep once and Martini is at **http://pizero2.local:8080**.

`switch-to-martini.sh` **mothballs** the Inky dashboard (and the old Inky weather display and Unicorn scroller, if present): it stops them starting on boot but deletes nothing, so their files, Python environment and settings stay put. To go back to the Inky:

```
sudo bash ~/martini/pi/switch-to-inky.sh
sudo shutdown -h now
```

and swap the Blinkt! for the Inky pHAT.

## What you need

- Raspberry Pi Zero 2 W with header pins, and a microSD card (the Zero 2's old card went to another project)
- Pimoroni Blinkt! (the one currently on the volume-remote Pi Zero)
- Power for the Pi, and the Pi and phone on the same Wi-Fi

## Set it up (about 15 minutes)

1. **Flash the card** with Raspberry Pi Imager: *Raspberry Pi OS Lite (64-bit)*. In the settings, set
   hostname `pizero2`, username `davidjforsyth`, your Wi-Fi, and turn on SSH with your key.
2. **Fit the Blinkt!** on the GPIO header with the Pi switched off. It sits over the board with the LEDs facing up (check Pimoroni's picture if unsure which way round).
3. **Log in** from Termius: `ssh davidjforsyth@pizero2.local`
4. **Install and fetch:**
   ```
   sudo apt update
   sudo apt install -y git python3-gpiozero
   git clone https://github.com/davidjforsyth/cf04-paddock ~/martini
   ```
5. **Try it:**
   ```
   python3 ~/martini/pi/martini_pi.py
   ```
   The lights sweep once to say hello. On your iPhone open **http://pizero2.local:8080**.
   The pill at the top should say *Linked to pizero2* and the intro ends with *Blinkt! lights on*.
   Press **Ctrl+C** to stop.
6. **Start it on boot:**
   ```
   sudo cp ~/martini/pi/martini.service /etc/systemd/system/
   sudo systemctl enable --now martini
   ```

### Updating

SSH in and type **`update`** from any folder. It pulls the latest from GitHub, checks the new code, restarts Martini only if it changed, and checks it comes back. If the new version has a mistake in it or doesn't start, it puts the old one back. `update --restart` restarts Martini even when nothing's changed.

First time only, to set up the shortcut:

```bash
cd ~/martini && git pull && bash pi/update.sh --restart
```

From the Mac without logging in: `ssh pizero2 update`.

## Other ways to connect: hotspot and USB cable

Home Wi-Fi only works at home. Run this once to add two more ways in (pick your own hotspot password):

```
sudo bash ~/martini/pi/setup-connectivity.sh "a-hotspot-password"
sudo reboot
```

| How | When | Then open |
|---|---|---|
| Home Wi-Fi | At home, Pi and phone on the same Wi-Fi | http://pizero2.local:8080 |
| Martini hotspot | Anywhere home Wi-Fi isn't around (the paddock). Join the Wi-Fi network **Martini-CF04** | http://10.42.0.1:8080 |
| USB cable | Phone or laptop plugged into the Pi's **data** port (the inner micro-USB, marked USB) | http://10.55.0.1:8080 |

- The hotspot comes on by itself when the Pi can't find home Wi-Fi at start-up. Back home, reboot it to rejoin home Wi-Fi.
- Over the USB cable the Pi appears as a wired network connection. This works on the Mac. On an iPhone with USB-C it should appear as a wired network too, but test it first: it's the least certain of the three. For the cable, your micro-USB to USB-C (female) lead goes in the Pi's data port, then a USB-C to USB-C cable to the phone or Mac.
- Power: if the Pi already has power on its PWR port, the phone or laptop on the data port can end up feeding power into it as well. For a quick test that's fine. In the car, it's tidier to power the Pi from the laptop or phone alone, or use a lead that carries data only.
- The Setup screen shows which way you're connected, and all three addresses.

## Taking it somewhere else (another house's Wi-Fi, or your phone)

On Legacy Pi OS (the Inky Zero 2) the automatic Martini hotspot isn't available, so the simplest backup is your **iPhone's Personal Hotspot**: save it on the Pi like any other network, switch Personal Hotspot on, and open Martini on that iPhone. `add-wifi.sh` works on both Legacy and current Pi OS.

Save the other Wi-Fi on the Pi before you go. It doesn't need to be in range:

```
sudo bash ~/martini/pi/add-wifi.sh "Their network name" "their password"
```

When you plug the Pi in there, it joins that network by itself, and Martini is at http://pizero2.local:8080 on any phone on the same Wi-Fi. If the .local address doesn't work on their router, use the hotspot or the cable below instead. If it can't find any saved network, the Martini hotspot comes on, so the demo still works.

## Logging a run: the green and red buttons

- **Green button** (GPIO 17, pin 11, to ground) **starts a run**; **red** (GPIO 27, pin 13, to ground) **stops it**. **Start run** and **Stop** on the Live screen do the same.
- On start, the lights blink white three times (on the line), then go. At the finish they flash green, the run is saved, and it appears in **Runs** on every linked phone ("Saved Demo run 3 · 36.88s").
- Stopped part way, the data is kept as a log file but not added to Runs. Stopped in the first three seconds, it's cancelled.
- No car yet, so each run is a demo: his onboard run, a little different corner by corner each time. On the car the same buttons will log the real CAN data.
- Saved runs live in `~/martini/pi/runs/`, notebook pages in `~/martini/pi/notes.json` (neither goes to GitHub). Remove a run from its page in Runs.

## Incidents and the black box

- The Pi keeps the last 72 seconds of everything (speed, revs, throttle, gear, water, battery, g-force, turning) all the time.
- **Hold the red button for 2 seconds**, tap **Report incident** on Live, or let the motion sensor spot an impact or a spin: the lights flash amber for five seconds while it records the aftermath, then it saves the minute before and the five seconds after. If a run was being logged, it stops and keeps that as a log file too.
- Incidents appear in **Runs → Incidents** with charts and a page to note what happened. They're kept in `~/martini/pi/incidents/` (not sent to GitHub).

### The motion sensor

1. Turn on I²C (the switch-over script does this; or `sudo raspi-config nonint do_i2c 0`), then reboot.
2. Wire the board: VIN → pin 1 (3.3V), GND → pin 9, SDA → pin 3, SCL → pin 5.
3. `sudo systemctl restart martini`. The log should say `motion sensor: LSM6DSOX/DSO32 at 0x6A` (or similar): `journalctl -u martini -n 5`.
4. In **Setup → Motion sensor**: choose which printed arrow points forward, then **Level it** with the board still and flat.
5. To try it without a board: `python3 pi/martini_pi.py --no-leds --motion fake-spin` pretends a spin 18 seconds into each run (`fake-impact` for a hit).

## Downloading runs

The Runs screen shows a **Logs on the car** card when Martini is opened from the Pi. Each saved run downloads as a CSV file (distance, time, speed, RPM, gear, throttle), or **Download all** gets a zip. In the prototype the Pi saves each replay it plays, so the downloads can be shown. On the car, the CAN logger writes the same files.

## Showing Andrew

- **Runs** or **Dash** → press play on any run: the video, the replay and the Blinkt! run together, lights climbing and flashing as he changes gear on screen. The page keeps the Pi in step twice a second, and if the video pauses to load, the lights wait for it.
- **Setup** → move *First light at* / *Shift at* and the Pi changes straight away. *Test lights* runs a sweep.
- **Live** → the Pi's own readings (pretend for now).
- **Live** → press the green button (or **Start run**): the lights do a run, and it turns up in **Runs** with its corner-by-corner breakdown. Fill in the notebook for it.
- Add it to the iPhone home screen from Safari's share menu for the green Martini icon.

## Notes

- It uses the `blinkt` Python library if it's installed; otherwise it drives the LEDs directly through gpiozero, so nothing else is needed.
- `python3 pi/martini_pi.py --no-leds` runs it with no hardware and draws the lights in the terminal instead.
- Shift settings are kept in `pi/settings.json` on the Pi (not in git).
- Away from home Wi-Fi (the paddock), the Pi can run its own hotspot so the phone connects straight to it. That's the next step once it goes in the car.

## Clean Sheet on the same Pi

Jim's [Clean Sheet](../clean-sheet/) can run on this Zero 2 as well, on port 8082 with its buttons on GPIO 16 and 26, so nothing clashes with Martini. Both read the same motion sensor. Install it once with `sudo bash ~/martini/clean-sheet/pi/install.sh`; after that `update` restarts it too when it changes.
