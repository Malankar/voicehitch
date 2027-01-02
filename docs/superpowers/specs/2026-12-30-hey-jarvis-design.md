# "Hey Jarvis" starts hands-free mode: design

Date: 2026-12-30. Status: approved and built (0.12.0).

Changed after the first use: the pause is 5 seconds, not 2, because the
recording stopped while the user was thinking. The wait for the first word is 10
seconds, not 5. The numbers below are the original ones.

Added after 0.12.2: the pause depends on the last words.

- After a word that hardly ever ends a sentence ("because", "and", "um") the
  recording waits 15 seconds, otherwise 5. A fixed word list decides, not an AI:
  it adds no delay and can be tested. It knows English only.
- The pill counts down the last 3 seconds, because a complete sentence does not
  show whether the user wants to add another one.
- "That's it, Jarvis" stops at once and is taken out of the text.

Test with Apple's recogniser and 6 computer voices: 6 of 6 end phrases heard, and
all pauses after complete and unfinished sentences told apart. Not tested with a
real voice when this was written.

## Why

The user wants to start dictation by voice, like "Okay Google" on a phone,
instead of with a key press. It is also the first step towards a voice
assistant that opens a project in Orca and starts Claude there. That assistant
is a separate project with its own design.

## Goals

1. Saying "Hey Jarvis" starts the hands-free mode that exists today, with the
   chosen provider (Claude, Gemini or ChatGPT).
2. The recording stops by itself about 2 seconds after the last word.
3. While the app waits for the phrase, no sound leaves the Mac.

## Non-goals

- Opening apps, folders or agents (the next project).
- Pressing Enter to send the text.
- "Hey Jarvis, fix the bug" in one breath. The user waits for the red pill.
- Choosing another phrase, or a phrase in another language.

## Anti-goals

- The microphone must never stay on unless the user turned this option on.
- Words heard while waiting must never be logged or saved.
- Holding or double-tapping the dictation key must work exactly as today.

## What the user sees

A new menu item, `Start with "Hey Jarvis"`, off by default.

1. The user turns it on. macOS asks for the Speech Recognition permission.
   The orange microphone dot stays on from now on.
2. The user says "Hey Jarvis". The pill appears: yellow "Connecting…" if the
   provider needs a moment, then red "Hands-free: pause or tap Fn to stop".
   A short sound plays when the pill turns red.
3. The user speaks. The words appear at the cursor as today.
4. After about 2 seconds without a new word, the recording stops and the text
   is completed as today. A tap on the dictation key also stops it.

| Case | What happens |
|---|---|
| No word within 5 seconds after the red pill | The recording is cancelled. The pill says "Heard nothing". Nothing is pasted. |
| The phrase is heard during a dictation | Ignored. |
| The provider is not ready | The "Not ready" pill, as for a double-tap. |
| No text box has focus | The box with the Copy button, as today. |
| Permission refused | The option goes back to off. A pill names the setting to change. |
| The Mac cannot recognise speech on the device | The menu item is greyed out and says why. |
| The screen is locked or the Mac sleeps | Listening stops. It starts again after unlock. |
| The microphone changes | Listening restarts with the new microphone. |

Hands-free mode started with a key does not get the 2-second stop. It keeps
running through pauses, as today.

## Approaches

**Hearing the phrase**

1. **Apple's `SFSpeechRecognizer`, forced to run on the device (picked by the
   user).** No new dependency, and it works on macOS 13. It needs one more
   permission.
2. **A small wake-word model (openWakeWord, Porcupine).** Made for this job and
   probably uses less power, but adds a dependency, a model file and a licence.
   This is the fallback if option 1 fails in daily use.

**Noticing the end of speech**

1. **No new word from the same recogniser for 2 seconds (my call).** Works the
   same for all three providers, and a fan or hiss does not count as speech.
2. **Loudness.** Simple, but it needs tuning for each room and microphone.
3. **The provider's live words.** ChatGPT's words come one to two seconds late,
   so a 2-second limit would cut people off.

## What the test showed

A throwaway app (`build/wake-test`, not in Git) used option 1:

| Test (computer voices) | Heard |
|---|---|
| "Hey Jarvis" alone | 12 of 12 |
| Followed by a sentence in one breath | 6 of 6 |
| The same with voices and hiss behind it | 4 of 6 |
| 8 similar sentences ("Hey Travis…") | 0 false starts |

It used about 5–10% of one core while there was speech. In a short try with the
real microphone, the user said that it heard them well. Battery use, a quiet
room and long daily use are not measured.

## How it fits the code (`main.swift`)

- **`WakeListener`, a new class.** It owns an `AVAudioEngine` and the
  recogniser. It reports two things: "phrase heard" and "a new word came". It
  knows nothing about sessions, keys or the pill.
  - It accepts "hey", "hi" or "hay" followed by "jarvis". The recogniser
    sometimes writes "hi jarvis" for "hey jarvis".
  - It starts a new recognition request about every 50 seconds and gives it the
    last 1.5 seconds of sound again, so a phrase is not cut in half.
  - After repeated errors it waits longer between tries, then turns itself off
    and says so in the menu.
- **`WakePhrase` and `PauseWatch`, plain logic without audio.** The first
  matches the phrase. The second decides "keep going", "stop" or "heard
  nothing" from the times of the words. Both go into `runLogicChecks()`.
- **`AppDelegate`.** "Phrase heard" calls the code behind `startHandsFree`, if
  `mode` is `.idle`. A flag marks this recording as started by voice, and only
  then does `PauseWatch` run. Its clock starts when `session.isListening`
  becomes true, so the "Connecting…" time does not count.
- **`Settings.wakePhrase`**, a `Bool` in `UserDefaults`, default false.
- **`Info.plist`:** add `NSSpeechRecognitionUsageDescription`, and correct the
  microphone text, which says that it records only while the key is held.
- **`build.sh`:** add `-framework Speech`. It is part of macOS.
- **`README.md`:** describe the option, the orange dot and the permission.

## Checks

- Logic checks: phrases that match and do not match; a pause of 1.9 s and of
  2.1 s; no speech at all; a key-started recording never stops on a pause.
- By hand, with each provider: start by voice, stop by pause, stop by key, say
  nothing, lock the screen, change the microphone.
- With the option off: no orange dot, and no new permission question.

## Risks

- **Bluetooth headsets.** An open microphone usually switches a headset such as
  AirPods to call quality, so music sounds worse all the time (from memory, to
  be tested). If so, the menu shows a hint to choose the Mac's own microphone.
- **Other languages.** The recogniser is set to US English. A Hindi test clip
  gave gaps of up to 1.9 seconds between its words, too close to the limit. So
  sound that is clearly louder than the room (10 dB, for about 0.2 seconds)
  counts as speech too. The longest gap was then 0.3 seconds.
- **People talking nearby.** Their words count as speech, so the recording may
  not stop by itself. The key and the 5-minute limit still stop it.
- **Two programs on one microphone.** The provider records while
  `WakeListener` also listens. macOS allows this, but it is tested first with
  each provider.
