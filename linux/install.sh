#!/bin/bash
# Installs VoiceHitch for this user and starts it. Run it again to update.
# It does not change which dictation tool Omarchy uses; it prints how to.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
bin="$HOME/.local/bin"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
units="$config/systemd/user"
plugin="malankar.voicehitch"
library="${XDG_DATA_HOME:-$HOME/.local/share}/voicehitch/livetext.so"

restart_fcitx5() {
  systemctl --user --quiet is-active omarchy-fcitx5.service || return 0
  systemctl --user restart omarchy-fcitx5.service
}

if [[ ${1:-} == "--uninstall" ]]; then
  if [[ $(omarchy-default-dictation 2>/dev/null) == "voicehitch" ]]; then
    echo "Omarchy still uses VoiceHitch. Choose another tool first, for example:" >&2
    echo "  omarchy-dictation-use superwhisper && hyprctl reload" >&2
    exit 1
  fi
  systemctl --user disable --now voicehitch.service || true
  rm -f "$bin/voicehitch" "$bin/omarchy-dictation-voicehitch" "$units/voicehitch.service"
  systemctl --user daemon-reload
  if [[ -d $config/omarchy/plugins/$plugin ]]; then
    omarchy plugin remove "$plugin" --yes
  fi
  if [[ -e $library ]]; then
    "$here/livetext.sh" remove
    restart_fcitx5
  fi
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

# The icon in Omarchy's bar.
if command -v omarchy >/dev/null; then
  mkdir -p "$config/omarchy/plugins/$plugin/i18n"
  install -m644 "$here"/bar/*.* "$config/omarchy/plugins/$plugin/"
  install -m644 "$here"/bar/i18n/* "$config/omarchy/plugins/$plugin/i18n/"
  # Omarchy's shell needs a moment to notice a new plugin.
  for _ in {1..20}; do
    omarchy bar put "$plugin" --section right >/dev/null 2>&1 && break
    sleep 0.25
  done
  omarchy bar put "$plugin" --section right || echo "The bar icon could not be added." >&2
fi

# The words in the text box while you speak. Everything else works without it.
if command -v g++ >/dev/null && pkg-config --exists Fcitx5Core Fcitx5Module 2>/dev/null; then
  before=$(sha256sum "$library" 2>/dev/null || true)
  if ! "$here/livetext.sh" build; then
    echo "The fcitx5 add-on did not compile, so words appear only at the end." >&2
  elif [[ $before != $(sha256sum "$library") ]]; then
    restart_fcitx5
  fi
else
  echo "Words appear only at the end: g++ or fcitx5 is missing." >&2
fi

echo "VoiceHitch is running."
echo "The first time, allow the AI tool to use VoiceHitch's own empty folder:"
echo "  voicehitch trust"
if command -v omarchy-dictation-use >/dev/null; then
  echo "To use it with Omarchy's dictation keys (Right Alt and Alt + Space):"
  echo "  omarchy-dictation-use voicehitch && hyprctl reload"
fi
