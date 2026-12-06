#!/bin/bash
# Save another Wi-Fi network on the Pi (e.g. a relative's, or your phone's Personal Hotspot) so it joins
# it automatically when in range. Add it at home, before you go: the network doesn't need to be in range.
# Works on current Raspberry Pi OS (NetworkManager) and on Legacy/Bullseye (wpa_supplicant).
#
# Usage:  sudo bash ~/martini/pi/add-wifi.sh "Network name" "password"
set -euo pipefail
SSID="${1:-}"; PASS="${2:-}"
if [[ $EUID -ne 0 ]]; then echo "Run with sudo."; exit 1; fi
if [[ -z $SSID || ${#PASS} -lt 8 ]]; then echo "Usage: sudo bash $0 \"Network name\" \"password\""; exit 1; fi

if command -v nmcli >/dev/null && systemctl is-active --quiet NetworkManager; then
  NAME="martini-wifi-$(echo "$SSID" | tr -cs 'A-Za-z0-9' '-' | sed 's/-*$//')"
  nmcli con delete "$NAME" >/dev/null 2>&1 || true
  nmcli con add type wifi ifname wlan0 con-name "$NAME" autoconnect yes ssid "$SSID" \
    wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PASS" connection.autoconnect-priority 0 >/dev/null
  echo "Saved \"$SSID\" (NetworkManager)."
else
  CONF=/etc/wpa_supplicant/wpa_supplicant.conf
  [[ -f $CONF ]] || { echo "Can't find $CONF"; exit 1; }
  cp "$CONF" "$CONF.martini-backup"
  # drop an older copy of the same network, then add it with a hashed password
  python3 - "$CONF" "$SSID" <<'PY'
import re,sys
p,ssid=sys.argv[1],sys.argv[2]
s=open(p).read()
s=re.sub(r'\n?network=\{[^}]*ssid="'+re.escape(ssid)+r'"[^}]*\}\n?','\n',s)
open(p,'w').write(s.rstrip()+'\n')
PY
  wpa_passphrase "$SSID" "$PASS" | sed '/#psk=/d' >> "$CONF"
  wpa_cli -i wlan0 reconfigure >/dev/null 2>&1 || true
  echo "Saved \"$SSID\" (wpa_supplicant). A copy of the old settings is in $CONF.martini-backup"
fi
echo "The Pi joins it whenever it's in range."
