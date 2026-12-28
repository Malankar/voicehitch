Hi team 👋

I built a small Mac app called **VoiceHitch** (it used to be ClaudeDictate) and I'd love for you to try it.

If you're tired of running local models, or paying for apps like Wispr Flow or Superwhisper, and you already have Claude, ChatGPT or Gemini, give this a try.

**What it does:** hold **Fn**, speak, release, and your words are typed into whatever text box you have selected: Slack, your editor, the browser, anywhere. It uses the voice dictation of a tool you already have, so there is no extra app to pay for. With Claude, dictation does not count against your usage limits; OpenAI and Google may limit how much you can dictate.

Handy extras:
• Double-tap Fn for hands-free mode (good for long messages).
• Tap Shift while recording to get a cleaned-up, professional version of what you said.
• Turn on "Translate to English" in the menu to speak in Hindi, Marathi, Tamil and more.
  (Rephrase and Translate make one small model call, so they use a little of your plan.)

**You need:** macOS 13+, and one of these, signed in: Claude Code with a Claude subscription (`claude auth login`), Codex CLI 0.180 or later with a ChatGPT account (`codex login`), or Antigravity CLI with a Google account (`agy login`). Pick it under "Provider" in the menu.

**Install (2 minutes):**
1. Download the DMG: https://github.com/Malankar/voicehitch/releases/latest/download/VoiceHitch.dmg
2. Drag VoiceHitch into Applications.
3. Run this once in Terminal: `xattr -d com.apple.quarantine /Applications/VoiceHitch.app`
4. Open it and allow Microphone and Accessibility.

**Feedback please!** Use "Send Feedback…" in the app's menu, or just reply here. Tell me what worked, what broke, and which apps it didn't paste into.

Full details: https://github.com/Malankar/voicehitch
