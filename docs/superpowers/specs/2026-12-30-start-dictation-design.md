# "Start dictation" and "Stop dictation": design

Date: 2026-12-30. Status: approved and built (0.15.0). Replaces the phrases in
`2026-12-30-hey-jarvis-design.md`; the pauses, the countdown and the keys there
stay as they are.

## Why

"Hey Jarvis" feels awkward to say, because the user is not calling anyone. The
user gives a command: start the dictation.

## What it does

- "Start dictation" starts a hands-free dictation. It counts only when it is said
  alone, with 0.7 seconds without a new word before and after it.
- "Stop dictation" ends a dictation that was started by voice, after 0.7 seconds
  without a new word. It is taken out of the text.
- While nothing is recorded, "stop dictation" starts one too, because Apple's
  recogniser sometimes writes "stop" for "start". This is off for 5 seconds after
  a dictation, so that a late "stop dictation" does not start a new one.
- "Hey Jarvis" and "That's it, Jarvis" no longer work. The name stays free for a
  voice assistant.

## Approaches

Apple's recogniser and 12 computer voices, without hints about the phrase:

| Phrase | Heard | |
|---|---|---|
| **"Start dictation" (picked by the user)** | 22 of 24 | Says what happens. Both misses were "stop dictation". |
| "Take a note", "Take this down" | 12 of 12 | Natural, but also common in normal talk. |
| "Hey Scribe", "Okay Hitch", "Hey Claude", "Hey Mac" | poor | Written as "describe", "ok it's" and so on. |

## Cost

The start comes about 0.7 seconds later than with "Hey Jarvis".
