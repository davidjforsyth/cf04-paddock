#!/usr/bin/env bash
# Clean Sheet on the Pi Zero 2: install it as a service next to Martini (or on its own).
# Run once:  sudo bash ~/martini/clean-sheet/pi/install.sh
# After that, `update` keeps both up to date.
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
USER_NAME="${SUDO_USER:-$(whoami)}"
REPO="$(cd "$HERE/../.." && pwd)"

if command -v raspi-config >/dev/null; then raspi-config nonint do_i2c 0 && echo "I2C on, for the motion sensor."; fi
usermod -aG i2c,gpio "$USER_NAME" 2>/dev/null || true

sed -e "s#/home/davidjforsyth/martini#$REPO#g" -e "s#^User=.*#User=$USER_NAME#" "$HERE/clean-sheet.service" > /etc/systemd/system/clean-sheet.service
systemctl daemon-reload
systemctl enable --now clean-sheet
sleep 3
if systemctl is-active --quiet clean-sheet; then
  echo "Clean Sheet is running: http://$(hostname).local:8082"
else
  echo "Clean Sheet didn't start. See:  journalctl -u clean-sheet -n 30"
  exit 1
fi
