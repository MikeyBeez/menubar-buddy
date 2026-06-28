#!/usr/bin/env bash
# Stop Menubar Buddy and remove its launch agent. Leaves your venv and settings alone.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LABEL="com.menubarbuddy"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
echo "Stopped Menubar Buddy and removed its launch agent."
echo "Left alone: $ROOT/.venv and settings at ~/Library/Application Support/Menubar Buddy"
echo "Delete those by hand if you want them gone too."
