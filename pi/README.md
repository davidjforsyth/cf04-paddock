# Martini on the Pi Zero 2 with a Blinkt!

A working stand-in for the in-car box. The Pi Zero 2 W runs a small Python service that:

- drives a Pimoroni **Blinkt!** (8 LEDs) as the **shift lights**: 3 green, 3 amber, 2 red, then all flashing red at the shift point
- serves the **Martini** app at `http://RaspberryPiZero2.local:8080`
- sends the app a live feed (about 20 updates a second)
- plays any replay you start in the app, so the lights run **in time with the replay on the phone**, then finish with a chequered flash
- takes the shift points and brightness from the app's Setup screen, and saves them on the Pi

With no car connected it pretends to be warming up in the paddock: idling with the odd blip, and one green LED gently breathing so you can see it's alive. Later the pretend engine gets swapped for the real CAN feed from the MBE 9A4.

## What you need

- Raspberry Pi Zero 2 W with header pins, and a microSD card (the Zero 2's old card went to another project)
- Pimoroni Blinkt! (the one currently on the volume-remote Pi Zero)
- Power for the Pi, and the Pi and phone on the same Wi-Fi

## Set it up (about 15 minutes)

1. **Flash the card** with Raspberry Pi Imager: *Raspberry Pi OS Lite (64-bit)*. In the settings, set
   hostname `RaspberryPiZero2`, username `davidjforsyth`, your Wi-Fi, and turn on SSH with your key.
2. **Fit the Blinkt!** on the GPIO header with the Pi switched off. It sits over the board with the LEDs facing up (check Pimoroni's picture if unsure which way round).
3. **Log in** from Termius: `ssh davidjforsyth@RaspberryPiZero2.local`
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
   The lights sweep once to say hello. On your iPhone open **http://RaspberryPiZero2.local:8080**.
   The pill at the top should say *Linked to RaspberryPiZero2* and the intro ends with *Blinkt! lights on*.
   Press **Ctrl+C** to stop.
6. **Start it on boot:**
   ```
   sudo cp ~/martini/pi/martini.service /etc/systemd/system/
   sudo systemctl enable --now martini
   ```

To update later: `cd ~/martini && git pull && sudo systemctl restart martini`

## Showing Andrew

- **Runs** → press play on any run: the replay and the Blinkt! run together, lights climbing and flashing at each shift.
- **Setup** → move *First light at* / *Shift at* and the Pi changes straight away. *Test lights* runs a sweep.
- **Live** → the Pi's own readings (pretend for now).
- Add it to the iPhone home screen from Safari's share menu for the green Martini icon.

## Notes

- It uses the `blinkt` Python library if it's installed; otherwise it drives the LEDs directly through gpiozero, so nothing else is needed.
- `python3 pi/martini_pi.py --no-leds` runs it with no hardware and draws the lights in the terminal instead.
- Shift settings are kept in `pi/settings.json` on the Pi (not in git).
- Away from home Wi-Fi (the paddock), the Pi can run its own hotspot so the phone connects straight to it. That's the next step once it goes in the car.
