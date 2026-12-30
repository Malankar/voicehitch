# VoiceHitch on Omarchy (Linux)

The Linux version is one Python file, [`linux/voicehitch`](../linux/voicehitch).
It uses the same trick as the Mac app: a hidden session of an AI tool you
already have does the speech-to-text. It needs nothing that Omarchy does not
already include.

## Before you start

Install one of these tools and sign in. Run the tool once in a terminal, so that
its own first-time setup is done.

| Provider | Tool | Sign-in |
|---|---|---|
| Claude | Claude Code (`claude`) | `claude auth login`, with a Claude subscription |
| Gemini | Antigravity CLI (`agy`) | `agy login`, with a Google account |

ChatGPT works only in the Mac app for now.

## Install

```sh
git clone https://github.com/Malankar/voicehitch.git
cd voicehitch
./linux/install.sh
voicehitch trust
```

`voicehitch trust` answers the tool's "Do you trust this folder?" question for
VoiceHitch's own empty folder, `~/.local/state/voicehitch/session`. You need it
once for each provider.

Then make VoiceHitch the tool behind Omarchy's dictation keys:

```sh
omarchy-dictation-use voicehitch && hyprctl reload
```

To go back, run the same command with the name of the other tool, for example
`superwhisper`.

## Use

| Keys | What they do |
|---|---|
| Hold `Right Alt` | Record while you hold the key |
| `Alt + Space` | Start recording; press again to stop. Stops by itself after 5 minutes, or after a minute of silence |

Click into a text box, wait for "Recording…" and speak. The text is pasted about
half a second after you stop. Your old clipboard comes back after the paste. If
it held several formats, only the picture or the text comes back. With no window
in front, the text stays on the clipboard and a notification says so.

`voicehitch --help` lists all commands. The useful ones:

```sh
voicehitch provider gemini   # or claude
voicehitch translate on      # Hindi, Tamil, … come out as English
voicehitch rephrase          # during a recording: polish the text before pasting
voicehitch last              # print the last transcript again
voicehitch status
```

To put `rephrase` on a key, add a line to `~/.config/hypr/bindings.lua`. Choose a
key that is free (`omarchy menu keybindings --print` lists the ones in use):

```lua
o.bind("SUPER + ALT + R", "Rephrase this dictation", "voicehitch rephrase")
```

## Differences from the Mac app

- The words are not typed while you speak. On Wayland a program cannot find out
  whether a text box has focus, and letters typed elsewhere would act as shortcuts.
- The keys are Omarchy's dictation keys. There is no Fn key: most Linux laptops
  do not report it.
- It records from the default microphone. Choose it in Omarchy's audio panel.
- There is no menu and no automatic update. To update, run `git pull` and
  `./linux/install.sh`.

On other Linux desktops the daemon and the commands work, but the text is only
copied to the clipboard, and you must bind the keys yourself. They need
`wl-clipboard` and `notify-send`. This is not tested.

## Problems

```sh
journalctl --user -u voicehitch   # transcripts are never logged
voicehitch restart
voicehitch selftest               # checks the hidden session, microphone off
```

## Uninstall

Choose another dictation tool first, then run `./linux/install.sh --uninstall`.
