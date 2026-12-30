# Recording pill with voice bars

## Why

The recording pill is a dot and a sentence ("Hands-free: tap Fn to stop…").
The user finds it old. Modern dictation apps show a small pill in which
something moves with the voice. That movement also proves that the microphone
hears you.

## Goals

- A small, modern capsule whose bars and glow follow the real voice.
- The same behaviour for Claude, Gemini and ChatGPT.
- Every state that the pill shows today can still be told apart.

Non-goals: buttons on the pill, a pill that stays on screen between
dictations, a setting for the look, any change to how dictation starts or stops.

It has failed if it loses or delays dictated words, makes the sound of a headset
worse, takes keyboard focus, or copies the artwork of another app.

## Approaches considered

Look (moving previews were shown to the user):

1. Capsule with bars in the icon's colours and a glow (picked by the user): small,
   shows loudness clearly, and looks like VoiceHitch.
2. The same with white bars: close to Wispr Flow.
3. Wide recorder with a scrolling waveform and a clock: more information, but
   the widest, and it distracts from the live text.
4. Flowing lines with a glow: shows loudness less clearly.

Voice level (the builder's choice):

1. The app measures the microphone itself while a dictation records (picked): one
   way for all three providers.
2. Take the level from what is already open (`AVAudioRecorder` for ChatGPT,
   `WakeListener` for "Hey Jarvis"): nothing for Claude and Gemini when "Hey
   Jarvis" is off, so approach 1 would be needed too.
3. Bars that move without a real level: simplest, but they would move while the
   microphone hears nothing.

## Design

### Look

- Capsule: 40 pt high, near-black, a thin border, 15 round bars. The width
  follows the content and changes smoothly.
- Bars: orange to red to pink, around the icon's red (#FF5F57).
- Glow: red, brighter when the voice is louder. There is no red dot any more.
- Same place as today: centred, 90 pt above the bottom of the visible frame.

### States

| State | Bars | Glow | Text |
|---|---|---|---|
| Connecting | small amber ripple | amber | Wait… |
| Holding the key | follow the voice | red | none |
| Hands-free, first 3 s of listening | follow the voice | red | Tap [fn] to stop |
| Hands-free, after that | follow the voice | red | [fn] |
| Started by "Hey Jarvis" | as hands-free | red | as hands-free |
| Rephrase is on | follow the voice | red | adds ✦ Rephrase |
| Pause countdown | low and grey | none | Stopping in 3 |
| Last 30 s | follow the voice | red | 0:24 left [fn] |
| Transcribing | wave in colour | none | none |
| Translating, Rephrasing | wave in colour | none | Translating… / Rephrasing… |

- [fn] is a small key cap with the label of the key that stops the recording.
- The 3 seconds count from the moment the app listens, not from the key press.
  A Shift tap or a countdown does not start them again.
- Short messages and errors keep their dot and their text, in the new capsule
  without bars. The transcript box gets the same background and border.
- The menu keeps the full sentences ("Hands-free: tap Fn to stop, or stop
  speaking").

### Voice level

- A small meter with its own `AVAudioEngine` starts when the app listens and stops
  when the recording ends. It never starts between dictations.
- It keeps only a loudness number. It saves, logs and sends no sound.
- It starts after the provider has the microphone, so it cannot delay it.
- The bars are scaled against the quiet of the room, so a quiet microphone moves
  them too. They rise fast and fall slowly.
- If the meter cannot start or the microphone changes and it cannot restart, the
  bars make a calm, fixed movement. The dictation goes on.

### Accessibility

With "Reduce motion" on in macOS, the glow is steady, the width changes at once,
and the ripple and wave stand still. The bars still follow the voice.

## Checks

- `--logic-check`: level scaling, the 3-second hint, and the text for each state.
- `--render-check`: one picture for each state in the table.
- By hand, by the user: all three providers, "Hey Jarvis", a Bluetooth headset
  (compare the transcript and the sound with v0.13.0), and a microphone change
  during a dictation.

The README changes too: it says "red 'Recording…' pill" and "Connecting…".

## Left to the builder

Exact spacing, easing and glow strength, following the preview.
