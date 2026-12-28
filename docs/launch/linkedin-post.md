If you're tired of running local models, or paying for apps like Wispr Flow or Superwhisper, and you already have Claude, ChatGPT or Gemini, give this a try.

VoiceHitch is a small, open-source Mac menu-bar app I built. Your words are typed into whatever text box you have selected: Slack, your editor, the browser, anywhere.

It uses the voice dictation of a tool you already have: Claude Code, OpenAI's Codex CLI or Google's Antigravity CLI. So there is no extra app to pay for. With Claude, dictation does not count against your usage limits; OpenAI and Google may limit how much you can dictate.

Hold Fn and speak. Your words appear at the cursor as you talk, and about a second after you release the key the text is complete.

How it works, in short:
• It runs the tool you chose in a hidden session and uses only its speech-to-text.
• With Claude, for example, a hook saves the transcript and blocks the prompt, so nothing is sent to a model.
• The app puts the text wherever your cursor is.

It also has hands-free mode for long messages, a one-tap "Rephrase" that turns rambling speech into clean text, and "Translate to English" for Hindi, Marathi, Tamil and other languages.

What I learned building it:
1. The first working version took a day. Making it reliable took two weeks and about 20 releases. Most of the work was edge cases: knowing whether a text box has focus, ignoring accidental key taps, and updating the app without losing macOS permissions.
2. Reusing a tool you already trust beats building from scratch. I wrote no speech-to-text code at all.
3. Using it daily is the best test. Almost every feature came from something that annoyed me while using it.
4. AI coding tools changed what one person can ship. This is a single Swift file with no dependencies, built with Claude Code as my pair programmer.

I wrote up how it works, the hard parts, and how to try it here: [BLOG POST LINK]

There is a 3-minute explainer video in the post, from when the app was called ClaudeDictate. I made it with an open-source Claude Code skill called make-video: https://github.com/Malankar/make-video-skill

The code is MIT-licensed on GitHub, and contributions are very welcome: https://github.com/Malankar/voicehitch

Note: this is a personal hobby project and is not affiliated with Anthropic, Google or OpenAI.

#macOS #OpenSource #ClaudeCode #DeveloperTools #Productivity #BuildInPublic
