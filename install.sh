#!/usr/bin/env bash
# Install Menubar Buddy: create a venv, install deps, and load a per-user launch agent
# so the little guy starts at login. Re-run any time to update.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
LABEL="com.menubarbuddy"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

echo "Installing Menubar Buddy from $ROOT"

if ! "$PY" -c 'import sysconfig,sys; sys.exit(0 if sysconfig.get_config_var("PYTHONFRAMEWORK") else 1)' 2>/dev/null; then
  echo
  echo "  Heads up: '$PY' is not a framework build of Python, so a menu-bar app may not"
  echo "  appear. Install Python from python.org or Homebrew (brew install python), then"
  echo "  re-run, e.g.:  PYTHON=/opt/homebrew/bin/python3 ./install.sh"
  echo
fi

[ -d "$ROOT/.venv" ] || "$PY" -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/pip" install -q --upgrade pip
"$ROOT/.venv/bin/pip" install -q -r "$ROOT/requirements.txt"

mkdir -p "$HOME/Library/LaunchAgents"
sed -e "s|@PYTHON@|$ROOT/.venv/bin/python|g" -e "s|@ROOT@|$ROOT|g" \
    "$ROOT/launchagents/$LABEL.plist.template" > "$PLIST"

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"

echo "Done. Look for the runner glyph in your menu bar -- settings live under it."
echo "The stars are farts. Check the menu. To remove: ./uninstall.sh"
