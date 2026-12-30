# Recording pill with voice bars: implementation plan

**Goal:** replace the dot and sentence of the recording pill with bars and a glow
that follow the voice.

**Spec:** `docs/superpowers/specs/2026-12-30-recording-pill-design.md`

**Files:** `main.swift` (all code), `README.md`. No new dependency. macOS 13 or later.
Commits need the user's yes, so no task commits.

## Review focus

- A very short hold: the meter must stop even when its engine is still starting.
- No microphone, or no permission yet: the meter must not crash or ask by itself.
- The microphone changes during a dictation: the meter restarts or the bars go calm.
- Someone speaks from the first moment, so there is no quiet to compare with.
- A new dictation inside 3 s of the last one: an old hint timer must not end the new hint.

## Task 1: what the pill says

- [x] Logic checks for each row of the state table, then
  `struct PillContent { bars: Bars; items: [Item] }` and
  `static func recording(listening:key:hint:countdown:secondsLeft:rephrase:)`.
  `key` is nil while a key is held. Order: connecting, countdown, last 30 s, hint, key.

## Task 2: loudness to bar height

- [x] Logic checks: silence gives 0, speech gives more than 0.5, a quiet microphone
  also passes 0.5, a loud room falls back to 0, speech from the first moment moves the bars.
- [x] `struct VoiceScale { mutating func height(_ decibels: Double, at: Date) -> Double }`, 0 to 1.

## Task 3: the meter

- [x] `final class VoiceMeter { var onHeight: (Double) -> Void; func start(); func stop() }`.
  Its `AVAudioEngine` lives on its own serial queue, so it never blocks the keys.
  It restarts after a configuration change, at most 5 times in one dictation.

## Task 4: the drawing

- [x] `final class PillView: NSView` draws the glow, capsule, bars and items in `draw(_:)`,
  so that `--render-check` can take pictures of it. A 60 Hz timer runs only while it shows.
- [x] `Overlay.show(_ content: PillContent)`; the message form of `show` loses `pulse`.
- [x] The transcript box gets the same background and border.
- [x] `--render-check` writes one picture per state.

## Task 5: the wiring

- [x] `showRecordingPill()` uses `PillContent.recording`; `render(_:)` starts and stops the meter.
- [x] The hint ends 3 s after the app listens.
- [x] README: replace the "red 'Recording…' pill" and "Connecting…" wording.

## Task 6: checks

- [x] `--logic-check`, `--render-check`, a run of the meter with the real microphone,
  the processor use of the animation, `build.sh`, and a review of the diff.
