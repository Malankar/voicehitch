#!/bin/bash
# The add-on for fcitx5 that shows the words in the text box while you speak.
#   livetext.sh build    Compile it into the user's data folder
#   livetext.sh remove   Delete it
# fcitx5 loads it, or lets go of it, the next time it starts.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}"
library="$data/voicehitch/livetext"
addon="$data/fcitx5/addon/voicehitch.conf"

case "${1:-}" in
  build)
    mkdir -p "${library%/*}" "${addon%/*}"
    # Compiled beside the old one and then moved: a running fcitx5 still uses the old file.
    read -ra flags < <(pkg-config --cflags --libs Fcitx5Core Fcitx5Module)
    g++ -std=c++20 -O2 -Wall -shared -fPIC -o "$library.new" "$here/livetext.cpp" "${flags[@]}"
    mv "$library.new" "$library.so"
    cat >"$addon" <<EOF
[Addon]
Name=VoiceHitch
Comment=Shows the words of a running dictation in the text box
Category=Module
Version=1
Library=$library
Type=SharedLibrary
OnDemand=False
Configurable=False

[Addon/Dependencies]
0=dbus
EOF
    ;;
  remove) rm -f "$library.so" "$addon" ;;
  *) echo "Usage: livetext.sh build|remove" >&2; exit 1 ;;
esac
