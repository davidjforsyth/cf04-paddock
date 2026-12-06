#!/bin/bash
# Save another Wi-Fi network on the Pi (e.g. a relative's) so it joins it automatically when in range.
# You can add it at home, before you go: the network doesn't need to be in range.
#
# Usage:  sudo bash ~/martini/pi/add-wifi.sh "Network name" "password"
set -euo pipefail
SSID="${1:-}"; PASS="${2:-}"
if [[ $EUID -ne 0 ]]; then echo "Run with sudo."; exit 1; fi
if [[ -z $SSID || ${#PASS} -lt 8 ]]; then echo "Usage: sudo bash $0 \"Network name\" \"password\""; exit 1; fi
NAME="martini-wifi-$(echo "$SSID" | tr -cs 'A-Za-z0-9' '-' | sed 's/-*$//')"
nmcli con delete "$NAME" >/dev/null 2>&1 || true
nmcli con add type wifi ifname wlan0 con-name "$NAME" autoconnect yes ssid "$SSID" \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PASS" connection.autoconnect-priority 0 >/dev/null
echo "Saved \"$SSID\". The Pi will join it whenever it's in range (and use the Martini hotspot if no saved network is)."
echo "Saved networks:"; nmcli -f NAME,TYPE con show | grep -i wifi || true
