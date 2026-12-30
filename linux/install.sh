#!/bin/bash
# Installs VoiceHitch for this user and starts it. Run it again to update.
# It does not change which dictation tool Omarchy uses; it prints how to.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
bin="$HOME/.local/bin"
units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

if [[ ${1:-} == "--uninstall" ]]; then
  if [[ $(omarchy-default-dictation 2>/dev/null) == "voicehitch" ]]; then
    echo "Omarchy still uses VoiceHitch. Choose another tool first, for example:" >&2
    echo "  omarchy-dictation-use superwhisper && hyprctl reload" >&2
    exit 1
  fi
  systemctl --user disable --now voicehitch.service || true
  rm -f "$bin/voicehitch" "$bin/omarchy-dictation-voicehitch" "$units/voicehitch.service"
  systemctl --user daemon-reload
  echo "Removed. Your settings stay in ~/.config/voicehitch and ~/.local/state/voicehitch."
  exit 0
elif (($# > 0)); then
  echo "Usage: install.sh [--uninstall]" >&2
  exit 1
fi

for tool in python3 wl-copy wl-paste; do
  command -v "$tool" >/dev/null || { echo "Missing: $tool" >&2; exit 1; }
done
if ! command -v claude >/dev/null && ! command -v agy >/dev/null; then
  echo "Install and sign in to Claude Code (claude) or the Antigravity CLI (agy) first." >&2
  exit 1
fi

install -Dm755 "$here/voicehitch" "$bin/voicehitch"
install -Dm755 "$here/omarchy-dictation-voicehitch" "$bin/omarchy-dictation-voicehitch"
install -Dm644 "$here/voicehitch.service" "$units/voicehitch.service"
systemctl --user daemon-reload
systemctl --user enable voicehitch.service
systemctl --user restart voicehitch.service

# The service counts as started a moment before it can take commands.
for _ in {1..50}; do
  "$bin/voicehitch" status >/dev/null 2>&1 && break
  sleep 0.1
done
if ! "$bin/voicehitch" status >/dev/null; then
  echo "It did not start. See: journalctl --user -u voicehitch" >&2
  exit 1
fi

echo "VoiceHitch is running."
echo "The first time, allow the AI tool to use VoiceHitch's own empty folder:"
echo "  voicehitch trust"
if command -v omarchy-dictation-use >/dev/null; then
  echo "To use it with Omarchy's dictation keys (Right Alt and Alt + Space):"
  echo "  omarchy-dictation-use voicehitch && hyprctl reload"
fi
