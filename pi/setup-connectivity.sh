#!/bin/bash
# Martini: extra ways to reach the Pi Zero 2, on top of home Wi-Fi.
#
#   1. USB cable   Plug a phone or laptop into the Pi's DATA port (the inner micro-USB, marked USB).
#                  The Pi appears as a wired network; Martini is at http://10.55.0.1:8080
#   2. Hotspot     When home Wi-Fi isn't in range (the paddock), the Pi makes its own Wi-Fi
#                  network "Martini-CF04"; Martini is at http://10.42.0.1:8080
#
# Usage:  sudo bash ~/martini/pi/setup-connectivity.sh "hotspot-password"
# Then reboot. Safe to run again (it replaces its own settings).
set -euo pipefail

PASS="${1:-}"
SSID="${MARTINI_SSID:-Martini-CF04}"
if [[ $EUID -ne 0 ]]; then echo "Run with sudo."; exit 1; fi
if [[ ${#PASS} -lt 8 ]]; then echo "Give a hotspot password of at least 8 characters:  sudo bash $0 \"password\""; exit 1; fi

CFG=/boot/firmware/config.txt; CMD=/boot/firmware/cmdline.txt
[[ -f $CFG ]] || CFG=/boot/config.txt
[[ -f $CMD ]] || CMD=/boot/cmdline.txt

echo "• Packages"
apt-get install -y dnsmasq-base >/dev/null

echo "• USB network on the data port"
# dwc2 lets the Zero's data port act as a device; g_ether makes it a USB network adapter
if ! grep -q '^dtoverlay=dwc2' "$CFG"; then
  cp "$CFG" "$CFG.martini-backup"
  printf '\n[all]\ndtoverlay=dwc2,dr_mode=peripheral\n' >> "$CFG"
fi
if ! grep -q 'modules-load=dwc2,g_ether' "$CMD"; then
  cp "$CMD" "$CMD.martini-backup"
  sed -i 's/\brootwait\b/rootwait modules-load=dwc2,g_ether/' "$CMD"
fi
# keep the same made-up MAC addresses each boot so phones and laptops remember the network
echo 'options g_ether host_addr=02:4d:61:72:74:31 dev_addr=02:4d:61:72:74:32' > /etc/modprobe.d/martini-g_ether.conf
nmcli con delete martini-usb >/dev/null 2>&1 || true
nmcli con add type ethernet ifname usb0 con-name martini-usb autoconnect yes \
  ipv4.method shared ipv4.addresses 10.55.0.1/24 ipv6.method disabled >/dev/null

echo "• Fallback hotspot ($SSID)"
nmcli con delete martini-hotspot >/dev/null 2>&1 || true
nmcli con add type wifi ifname wlan0 con-name martini-hotspot autoconnect yes ssid "$SSID" \
  802-11-wireless.mode ap 802-11-wireless.band bg \
  ipv4.method shared ipv4.addresses 10.42.0.1/24 ipv6.method disabled \
  wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$PASS" \
  connection.autoconnect-priority -10 >/dev/null
# home Wi-Fi keeps a higher priority, so the hotspot only comes on when home Wi-Fi isn't found

echo
echo "Done. Reboot with:  sudo reboot"
echo "  Home Wi-Fi : http://$(hostname).local:8080"
echo "  Hotspot    : join \"$SSID\", then http://10.42.0.1:8080   (comes on when home Wi-Fi isn't around)"
echo "  USB cable  : data port to phone/laptop, then http://10.55.0.1:8080"
echo "Back at home after using the hotspot? Reboot it to rejoin home Wi-Fi."
