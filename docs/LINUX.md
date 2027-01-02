# VoiceHitch on Omarchy (Linux)

The Linux version is one Python file, [`linux/voicehitch`](../linux/voicehitch),
with an icon for Omarchy's bar, a recording pill and a small add-on for `fcitx5`, the input method
that Omarchy runs.
It uses the same trick as the Mac app: a hidden session of an AI tool you
already have does the speech-to-text. It needs nothing that Omarchy does not
already include, except for the optional start by voice.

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
| `Alt + Space` | Start recording; press again to stop. Stops by itself after 5 minutes, or after a minute of silence. The last 30 seconds are counted down |

Click into a text box, wait for the pill with the red glow and speak. Its bars move
with your voice. The words appear in the
text box, underlined, while you speak. About half a second after you stop, the
final text replaces them. Your old clipboard comes back after the paste. If
it held several formats, only the picture or the text comes back. With no window
in front, the text stays on the clipboard and a notification says so.

The waveform icon in the bar shows the state. It is grey when dictation is not
ready and coloured while it records, with "Hands-free" beside it in that mode.
Click it to start or stop hands-free mode. Right-click it for the menu: copy the
last transcript, choose the provider, turn settings on or off, and open the audio
panel to choose the microphone. During a recording, a right-click has the text
polished before it is pasted instead.

`voicehitch --help` lists all commands. The useful ones:

```sh
voicehitch provider gemini   # or claude
voicehitch translate on      # Hindi, Tamil, … come out as English
voicehitch live off          # paste at the end only, no words while you speak
voicehitch voice on          # start by saying "Start dictation", see below
voicehitch rephrase          # during a recording: polish the text before pasting
voicehitch last              # print the last transcript again
voicehitch status
```

To put `rephrase` on a key, add a line to `~/.config/hypr/bindings.lua`. Choose a
key that is free (`omarchy menu keybindings --print` lists the ones in use):

```lua
o.bind("SUPER + ALT + R", "Rephrase this dictation", "voicehitch rephrase")
```

## Start by voice

This is off by default. It needs `python-vosk`, an offline speech recogniser from
Arch's own packages, and its English model (40 MB to download, 68 MB on disk):

```sh
./linux/install.sh --voice
voicehitch voice on
```

1. Say "Start dictation" on its own. Wait for the red pill and a short sound.
2. Speak.
3. Say "Stop dictation", or press `Alt + Space`. The words "Stop dictation" are not
   in the text.

You can also just stop speaking. The recording stops 5 seconds after your last
word, or 15 seconds after a word such as "because", "and" or "um". The last 3
seconds are counted down. If you say nothing for 10 seconds, the recording is
thrown away.

- While it is on, the microphone stays open. It is closed while Hyprland's screen
  is locked. `voicehitch voice off` closes it at once.
- While VoiceHitch waits, the sound stays on your PC. The words are not saved
  or logged.
- Make a short pause before and after "Start dictation". In a sentence, such as
  "Can you start dictation for me?", it does nothing.
- "Stop dictation" and the longer wait work in English only. People talking near
  you count as speech, so the recording may not stop by itself.
- A recording started with a key does not stop on a pause or on "Stop dictation".
- It was tested with computer voices only.

## The words while you speak

The add-on, [`linux/livetext.cpp`](../linux/livetext.cpp), shows the words the way
an input method shows a word that is being composed. They are not part of the
document until the final text is pasted. `install.sh` compiles it, which needs
`g++`. Without it, the text appears only at the end.

- Tested in foot, Chromium, Chrome and Orca. An app that does not work with
  input methods shows the text only at the end. Password boxes never show it.
- Text in other scripts (Devanagari, Tamil, …) appears only at the end.
- Of a very long dictation only the last part is shown until you stop.
- After a large `fcitx5` update, run `./linux/install.sh` again.

## Compared with the Mac app

| Feature | Linux |
|---|---|
| Hold to talk, hands-free mode | Yes, on Omarchy's dictation keys |
| Words appear while you speak | Yes, see above |
| Claude | Yes |
| Gemini | Yes, tested with Antigravity CLI 1.6.4 |
| ChatGPT | No |
| Translate to English, rephrase | Yes. Translate is in the icon's menu; rephrase is a command, also by right-click on the icon. No Shift tap |
| Old clipboard comes back, copy the last transcript | Yes, in the icon's menu or with `voicehitch last` |
| Starts at login, starts again after a failure | Yes |
| Choose the keys in a menu | No, change them in Hyprland. There is no Fn key: most Linux laptops do not report it |
| Choose the microphone in a menu | The menu opens Omarchy's audio panel. VoiceHitch uses the default microphone from there |
| Start and stop by voice | Yes, see above. "Stop dictation" does not start a recording, as it does on the Mac |
| Countdown for the last 30 seconds of hands-free mode | Yes |
| Pill with bars that move with your voice | Yes. It always names `Alt + Space` as the key that stops hands-free mode. Without Omarchy's shell, messages show the state |
| Box with a Copy button when no text box has focus | No. With no window in front, the text is copied and a notification says so |
| Automatic updates | No, run `git pull` and `./linux/install.sh` |
| Send Feedback | No |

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
It leaves `python-vosk` installed; `sudo pacman -Rs python-vosk` removes it.
