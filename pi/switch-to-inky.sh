#!/bin/bash
# Put the Inky dashboard back: stop Martini starting on boot and turn the Inky dashboard on again.
# Martini's files stay in place, so switch-to-martini.sh brings it straight back.
#
# Usage:  sudo bash ~/martini/pi/switch-to-inky.sh     then power off, swap the Blinkt! for the Inky pHAT, power on
set -euo pipefail
if [[ $EUID -ne 0 ]]; then echo "Run with sudo."; exit 1; fi
systemctl disable --now martini >/dev/null 2>&1 || true
echo "• Martini: stopped and won't start on boot"
if systemctl list-unit-files | grep -q '^inky-dashboard.service'; then
  systemctl enable inky-dashboard >/dev/null 2>&1
  echo "• Inky dashboard: will start on boot"
else
  echo "• Inky dashboard service not found. Reinstall it from home-projects/pi/Inky/inky-dashboard/README.md"
fi
mkdir -p /var/lib/martini && echo "$(date '+%F %T') back to inky-dashboard" >> /var/lib/martini/switch.log
echo
echo "Done. Now:  sudo shutdown -h now   then swap the Blinkt! for the Inky pHAT and power on."
