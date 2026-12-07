#!/bin/bash
# Mothball whatever else drives a pHAT on this Pi (Inky dashboard, old Inky weather display, Unicorn
# scroller) and start Martini on boot instead. Nothing is deleted: their files, Python environment and
# service files stay where they are. Undo with switch-to-inky.sh.
#
# Usage:  sudo bash ~/martini/pi/switch-to-martini.sh     then power off, swap the pHAT for the Blinkt!, power on
set -euo pipefail
if [[ $EUID -ne 0 ]]; then echo "Run with sudo."; exit 1; fi
HERE="$(cd "$(dirname "$0")" && pwd)"; USER_HOME="$(dirname "$(dirname "$HERE")")"; OWNER="$(stat -c %U "$HERE")"

echo "• Mothballing the other pHAT programs (kept, just not started)"
for s in inky-dashboard inky-ui unicorn-scroll; do
  if systemctl list-unit-files "$s.service" >/dev/null 2>&1 && systemctl list-unit-files | grep -q "^$s.service"; then
    systemctl disable --now "$s" >/dev/null 2>&1 || true
    echo "  $s: stopped and won't start on boot"
  fi
done
mkdir -p /var/lib/martini && echo "$(date '+%F %T') mothballed: inky-dashboard inky-ui unicorn-scroll (where present)" >> /var/lib/martini/switch.log

echo "• Packages"
apt-get install -y python3-gpiozero git >/dev/null

echo "• Martini service"
sed -e "s#/home/davidjforsyth/martini#$USER_HOME/$(basename "$(dirname "$HERE")")#g" -e "s#^User=.*#User=$OWNER#" \
  "$HERE/martini.service" > /etc/systemd/system/martini.service
systemctl daemon-reload
systemctl enable martini >/dev/null 2>&1
# the motion sensor talks over I2C (pins 3 and 5)
if command -v raspi-config >/dev/null; then raspi-config nonint do_i2c 0 && echo "I2C on, for the motion sensor."; fi
# one-word updates from any folder:  update
if [ ! -e /usr/local/bin/update ] || [ "$(readlink -f /usr/local/bin/update)" = "$HERE/update.sh" ]; then
  ln -sf "$HERE/update.sh" /usr/local/bin/update && echo "Shortcut added: type  update  to get the latest Martini."
fi
echo
echo "Done. Now:  sudo shutdown -h now"
echo "Take the Inky pHAT off, fit the Blinkt!, power back on."
echo "The lights sweep once when Martini starts; then open http://$(hostname).local:8080"
