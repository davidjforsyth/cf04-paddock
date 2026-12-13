#!/usr/bin/env bash
# Martini on the Pi Zero 2: pull the latest from GitHub and restart Martini if anything changed.
# After the first run, just type `update` from any folder (it adds /usr/local/bin/update -> this script).
#   update            pull, check, restart only if the code changed
#   update --restart  restart Martini even if nothing changed
# If the new version has a mistake in it, or doesn't come up within 30 seconds, the old one is put back.
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
REPO="$(dirname "$HERE")"
SERVICE=martini
PORT=8080
cd "$REPO"

# ---- the one-word shortcut
if [ "$(readlink -f /usr/local/bin/update 2>/dev/null)" != "$HERE/update.sh" ]; then
  if [ -e /usr/local/bin/update ] || { command -v update >/dev/null 2>&1 && [ "$(command -v update)" != /usr/local/bin/update ]; }; then
    echo "(Not adding the 'update' shortcut: something called 'update' already exists.)"
  elif sudo ln -sf "$HERE/update.sh" /usr/local/bin/update; then
    echo "Shortcut added: from now on, just type  update"
  fi
fi

healthy() {   # Martini answers /api/hello within 30 seconds
  for _ in $(seq 30); do
    python3 - "$PORT" <<'EOF' >/dev/null 2>&1 && return 0
import json, sys, urllib.request
j = json.load(urllib.request.urlopen(f"http://127.0.0.1:{sys.argv[1]}/api/hello", timeout=2))
sys.exit(0 if j.get("app") == "martini" else 1)
EOF
    sleep 1
  done
  return 1
}

before="$(git rev-parse HEAD)"
echo "Martini: checking GitHub…"
if ! git pull --ff-only --quiet; then
  echo "Couldn't pull. If you've edited files on the Pi, 'git status' shows which; 'git stash' puts them aside."
  exit 1
fi
after="$(git rev-parse HEAD)"

if [ "$before" = "$after" ] && [ "${1:-}" != "--restart" ]; then
  echo "Already up to date ($(git log -1 --format='%h %s' | cut -c1-70))."
  exit 0
fi
if [ "$before" != "$after" ]; then
  echo "New:"; git log --format='  %h %s' "$before..$after" | cut -c1-90
fi

# ---- check the new code compiles before touching the running service
if ! python3 -m py_compile "$REPO/pi/martini_pi.py" "$REPO/clean-sheet/pi/clean_sheet_pi.py" 2>/tmp/martini-update.err; then
  echo "The new version has a mistake in it, so I've put the old one back:"; tail -3 /tmp/martini-update.err | sed 's/^/  /'
  git reset --hard --quiet "$before"
  exit 1
fi

# ---- the service file itself may have changed
if ! git diff --quiet "$before" "$after" -- pi/martini.service; then
  echo "The service file changed: run  sudo bash ~/martini/pi/switch-to-martini.sh  to install it."
fi

if ! git diff --quiet "$before" "$after" -- pi/martini_pi.py || [ "${1:-}" = "--restart" ]; then
  echo "Restarting Martini…"
  sudo systemctl restart "$SERVICE"
  if healthy; then
    echo "Martini is up: http://$(hostname).local:$PORT"
  else
    echo "Martini didn't come back, so I've put the old version back."
    git reset --hard --quiet "$before"
    sudo systemctl restart "$SERVICE"
    if healthy; then echo "The old version is running again."; else echo "Still not answering: try  journalctl -u martini -n 30"; fi
    exit 1
  fi
else
  echo "Martini itself hasn't changed, so no restart needed. Refresh the page to see anything new."
fi

# ---- Clean Sheet (Jim's Beetle), if it's installed on this Pi
if systemctl list-unit-files clean-sheet.service >/dev/null 2>&1 && systemctl list-unit-files clean-sheet.service | grep -q clean-sheet; then
  if ! git diff --quiet "$before" "$after" -- clean-sheet/pi/clean_sheet_pi.py || [ "${1:-}" = "--restart" ]; then
    echo "Restarting Clean Sheet…"
    sudo systemctl restart clean-sheet
    ok=1
    for _ in $(seq 30); do
      if python3 -c "import json,sys,urllib.request; sys.exit(0 if json.load(urllib.request.urlopen('http://127.0.0.1:8082/api/hello',timeout=2)).get('app')=='clean-sheet' else 1)" 2>/dev/null; then ok=0; break; fi
      sleep 1
    done
    if [ $ok -eq 0 ]; then
      echo "Clean Sheet is up: http://$(hostname).local:8082"
    else
      echo "Clean Sheet didn't come back. See:  journalctl -u clean-sheet -n 30"
    fi
  fi
  if ! git diff --quiet "$before" "$after" -- clean-sheet/pi/clean-sheet.service; then
    echo "Clean Sheet's service file changed: run  sudo bash ~/martini/clean-sheet/pi/install.sh  to install it."
  fi
fi
