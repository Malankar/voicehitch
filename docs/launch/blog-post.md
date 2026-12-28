# Hold a key, speak, and your words appear: building VoiceHitch

If you're tired of running local models, or paying for apps like Wispr Flow or
Superwhisper, and you already have Claude, ChatGPT or Gemini, give this a try.

**VoiceHitch** is a small Mac menu-bar app I built. You hold a key and speak, and
your words are typed into whatever text box you have selected: Slack, your
editor, the browser, anywhere.

It has no speech model of its own. It uses the voice dictation of an AI tool you
already have, and you choose which one in the menu:

| Provider | Tool it uses | Sign-in |
|---|---|---|
| Claude | Claude Code (`claude`) | Claude subscription |
| ChatGPT | Codex CLI (`codex`) 0.180 or later | ChatGPT account |
| Gemini | Antigravity CLI (`agy`) | Google account |

So there is no extra app to pay for. With Claude, dictation does not count
against your usage limits: Claude Code's
[voice dictation docs](https://code.claude.com/docs/en/voice-dictation) say
transcription "does not consume Claude messages or tokens and does not count
toward the limits shown in `/usage`." OpenAI and Google may limit how much you can
dictate on your plan. The optional Rephrase and Translate features make one small
model call each, with the provider you chose.

It is free, open source (MIT), and on GitHub:
**https://github.com/Malankar/voicehitch**

> VoiceHitch is a hobby project. It is not made by, or affiliated with,
> Anthropic, Google or OpenAI. Up to version 0.9.2 it was called ClaudeDictate.

Watch the 3-minute explainer video: https://youtu.be/Q4MZ2HP7PSM
(It was made when the app was still called ClaudeDictate and worked only with
Claude.)

## What it does

1. Click into any text box: Slack, Gmail, VS Code, a Google Doc, a terminal.
2. Hold **Fn** and speak.
3. Your words appear at the cursor while you speak. Release **Fn**, and about a
   second later the text is complete.

That is the whole idea. On top of it, a few features grew out of daily use:

- **Hands-free mode.** Double-tap Fn, talk for as long as you like, tap Fn once
  to stop. Good for long messages and meeting notes.
- **Rephrase.** Tap Shift once while recording, and the text is cleaned up
  before it is pasted. "so um I think we should like ship it friday" becomes
  "I think we should ship it on Friday."
- **Translate to English.** Speak in Hindi, Marathi, Tamil or another language,
  and get English text.
- **Copy fallback.** If no text box has focus, the text is not lost. It goes to
  the clipboard and a small box shows it with a Copy button.
- **Your choice of key and microphone**, start at login, and automatic updates
  from GitHub releases.

## How it works

VoiceHitch does not do any speech-to-text itself. It borrows the dictation of the
tool you chose, and makes sure nothing else happens.

Here is what happens during one dictation with Claude:

1. **At launch**, the app starts the normal `claude` program in a hidden
   pseudo-terminal, with voice dictation in tap mode.
2. **You hold Fn.** The app presses `Space` in that hidden session. Claude Code
   starts recording, and a red "Recording…" pill appears on screen.
3. **You release Fn.** The app presses `Space` again. Claude Code finishes the
   transcript and submits it as a prompt.
4. **A `UserPromptSubmit` hook catches the prompt.** The hook saves the text to a
   file and exits with code 2. Exit code 2 blocks the prompt, so it is never sent
   to a model.
5. **The app reads the file** and puts the final text at your cursor. The words
   you saw while speaking were a first guess, so it corrects the parts that
   differ.

**Gemini** works in a similar way: the app presses F5 in a hidden Antigravity CLI
session, and takes the text out of its prompt box before anything is submitted.

**ChatGPT** is different, because the Codex CLI has no dictation key. The app
records the microphone itself and hands the clip to a hidden Codex session, which
turns it into text. For the live words it sends the current phrase about once a
second. That sends your speech to OpenAI about four to six times; turning off
"Type as you speak" sends it once.

In all three cases only the speech-to-text step runs. No agent runs and no prompt
is sent to a model. Rephrase and Translate are the only features that call a
model, on your own sign-in.

A few safety choices were important to me:

- With Claude, the hidden session loads none of your plugins, hooks or MCP servers
  (`--setting-sources project --strict-mcp-config`) and has no tools
  (`--tools ""`). Even if a prompt slipped past the hook, Claude could only reply
  with text. It could not read files or run commands.
- The hidden Codex session loads none of your plugins, hooks or MCP servers
  either. The Antigravity CLI has no switch for that, so there every kind of tool
  is denied instead.
- The app watches key presses only to notice the dictation keys. It does not
  record or store them, and it does not log transcripts.
- The transcript is marked as transient on the clipboard, so clipboard managers
  that respect that marker do not keep it.
- Your audio goes to the provider you chose, Anthropic, Google or OpenAI, through
  your own sign-in and its own tool.

The whole app is one Swift file (`main.swift`) plus a build script. There is no
Xcode project and no third-party dependency.

## The hard parts

The core idea worked on day one. Making it feel reliable took the next two
weeks and about twenty releases. Some examples:

- **Knowing whether there is a text box.** If the app pastes when nothing has
  focus, the text is lost. macOS tells you what has focus through the
  Accessibility API, but Chrome and Electron apps (Slack, VS Code) only report it
  to screen readers. The fix was to ask them to turn that mode on
  (`AXEnhancedUserInterface` for Chromium browsers, `AXManualAccessibility` for
  Electron apps) when they come to the front.
- **Accidental taps.** Fn is also used for shortcuts like Fn+Arrow. A dictation
  only starts if the key is held on its own for 0.2 seconds, and a recording
  shorter than 0.7 seconds is thrown away.
- **Updates without losing permissions.** macOS ties the microphone and
  Accessibility permissions to the app's signature. Releases are signed with one
  self-signed certificate, and the updater installs a new version only if it is
  signed with that same certificate.
- **Translation that keeps the meaning.** Word-by-word translation of loose
  speech reads badly. The prompt now asks for the meaning, and keeps a dictated
  request as a request instead of answering it.

## Try it

You need macOS 13 or later, and one of these tools, installed and signed in:

- Claude Code with a Claude subscription (`claude auth login`)
- Codex CLI 0.180 or later with a ChatGPT account (`codex login`)
- Antigravity CLI with a Google account (`agy login`)

Claude Code and the Codex CLI do not work here with an API key.

1. Download `VoiceHitch.dmg` from the
   [Releases page](https://github.com/Malankar/voicehitch/releases/latest)
   and drag the app into Applications.
2. The app is not signed with an Apple Developer certificate, so run this once:

   ```sh
   xattr -d com.apple.quarantine /Applications/VoiceHitch.app
   ```

3. Open it, allow the microphone and Accessibility, then hold Fn and talk.

To build from source, install the Xcode Command Line Tools and run `./build.sh`.

A fair warning: the app depends on the keys and screen text of Claude Code and the
Antigravity CLI, and on an unfinished setting of the Codex CLI, so an update of
any of them can break it. It also uses these tools in a way their makers do not
document, so check the terms of your plan before relying on it.

## Contributions are welcome

This started as a tool for myself, and I would love help making it better. Some
ideas where help would be great:

- Testing on more apps and reporting where focus detection or pasting fails.
- Better handling of very short phrases (with Claude, under three words they take
  about 3 seconds longer today).
- A proper Apple Developer signature and notarisation, so the Terminal step goes
  away.
- Ideas for new features, and fixes for anything that annoys you.

Open an issue or a pull request on
[GitHub](https://github.com/Malankar/voicehitch), or use "Send Feedback…" in
the app's menu. If it saves you some typing, a star on the repo helps others find
it.

## How I made the video above

I made the explainer video with an open-source Claude Code skill called
**make-video**. You give it a short brief, and it builds the slides, a voiceover
and captions, all on your own Mac. The slides are rendered with Playwright, the
voice comes from a text-to-speech step, and ffmpeg puts it together into an MP4
with burned-in captions and an `.srt` file.

Get it here: https://github.com/Malankar/make-video-skill
