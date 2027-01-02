#!/bin/bash
# Installs VoiceHitch for this user and starts it. Run it again to update.
# It does not change which dictation tool Omarchy uses; it prints how to.
# With --voice it also installs the offline recogniser behind "Start dictation".
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
bin="$HOME/.local/bin"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
units="$config/systemd/user"
plugin="malankar.voicehitch"
data="${XDG_DATA_HOME:-$HOME/.local/share}/voicehitch"
library="$data/livetext.so"
model="$data/voice-model"
model_name="vosk-model-small-en-us-0.15"
model_sha256="30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"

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
  rm -rf "$model"
  echo "Removed. Your settings stay in ~/.config/voicehitch and ~/.local/state/voicehitch."
  exit 0
elif (($# > 1)) || [[ ${1:-} != "" && ${1:-} != "--voice" ]]; then
  echo "Usage: install.sh [--voice | --uninstall]" >&2
  exit 1
fi

if [[ ${1:-} == "--voice" ]]; then
  if ! python3 -c "import vosk" 2>/dev/null; then
    command -v pacman >/dev/null || { echo "Install the Python module vosk first." >&2; exit 1; }
    sudo pacman -S --needed python-vosk
  fi
  if [[ ! -d $model/am ]]; then
    echo "Downloading the English model (40 MB)…"
    mkdir -p "$data"
    download=$(mktemp -d "$data/download.XXXXXX")
    trap 'rm -rf "$download"' EXIT
    curl -fL --progress-bar -o "$download/model.zip" "https://alphacephei.com/vosk/models/$model_name.zip"
    echo "$model_sha256  $download/model.zip" | sha256sum --check --quiet
    python3 -m zipfile -e "$download/model.zip" "$download"
    rm -rf "$model"
    mv "$download/$model_name" "$model"
  fi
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
  # A running shell keeps the code of an icon that it has already loaded.
  widget="$config/omarchy/plugins/$plugin/BarWidget.qml"
  [[ -e $widget ]] && ! cmp -s "$here/bar/BarWidget.qml" "$widget" && restart_shell=1
  mkdir -p "$config/omarchy/plugins/$plugin/i18n" "$config/omarchy/plugins/$plugin/pill"
  # The pill has its own folder: a running shell does not see a new file in a
  # folder that it has already read. It comes first, as the manifest names it.
  install -m644 "$here"/bar/pill/* "$config/omarchy/plugins/$plugin/pill/"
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
if [[ ${restart_shell:-} ]]; then
  echo "To load the new bar icon and its menu:"
  echo "  omarchy restart shell"
fi
echo "The first time, allow the AI tool to use VoiceHitch's own empty folder:"
echo "  voicehitch trust"
if [[ ${1:-} == "--voice" ]]; then
  echo "To start by saying \"Start dictation\" (this keeps the microphone open):"
  echo "  voicehitch voice on"
fi
if command -v omarchy-dictation-use >/dev/null; then
  echo "To use it with Omarchy's dictation keys (Right Alt and Alt + Space):"
  echo "  omarchy-dictation-use voicehitch && hyprctl reload"
fi
