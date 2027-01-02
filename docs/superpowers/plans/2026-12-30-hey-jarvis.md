# "Hey Jarvis" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Saying "Hey Jarvis" starts VoiceHitch's hands-free mode, and a 2-second pause ends it.

**Architecture:** Plain logic (`WakePhrase`, `PauseWatch`) decides from words and times. `WakeListener` turns the microphone into words with Apple's on-device recogniser. `AppDelegate` connects them to the hands-free mode that exists.

**Tech Stack:** Swift 5 mode, AppKit, AVFoundation, Speech (`SFSpeechRecognizer`). No new third-party dependency.

**Spec:** `docs/superpowers/specs/2026-12-30-hey-jarvis-design.md`

## Global Constraints

- macOS 13.0 or later, arm64 and x86_64. All app code stays in `main.swift`.
- `requiresOnDeviceRecognition = true` on every request; locale `en-US`.
- The option is off by default. When it is off: no audio engine, no permission question.
- Never log or save words that `WakeListener` hears. Log only events, such as "wake phrase heard".
- Key-started dictations keep today's behaviour, pauses included.
- Commit messages: plain sentences like the existing ones, no Claude attribution. Do not push.
- Do not start the app with `open` from a T3 Code session; T3 Code kills it after some minutes. The user starts it from Finder.

## Review Focus

1. The phrase is heard while the dictation key is down: nothing starts (Task 3).
2. The user turns the option off during a voice-started recording: that recording still ends on a pause, then listening stops (Task 3).
3. The recogniser fails during a voice-started recording: it must not count as a pause; the key and the 5-minute limit stop it (Task 1, Task 3).
4. The provider ends the recording by itself: the next key-started recording must not inherit the pause stop (Task 3).
5. The recogniser sends the phrase again as its guess changes: one start only (Task 2).

## Files

- `main.swift`: new section `// MARK: - Wake phrase` before `// MARK: - Updates`; checks in `runLogicChecks()`; `Settings`; `AppDelegate`; the entry point.
- `Info.plist`, `build.sh`, `README.md`.
- Reference only: `build/wake-test/wake.swift`, the throwaway test. Reuse its request renewal, not its logging.

---

### Task 1: The logic

**Files:** Modify `main.swift` (new section, and `runLogicChecks()`).

**Interfaces (produces):**

```swift
enum WakePhrase {
    static func isIn(_ text: String) -> Bool
}
struct PauseWatch {
    enum Verdict { case keepGoing, stop, heardNothing }
    static let pause: TimeInterval = 2
    static let firstWord: TimeInterval = 5
    init(listeningSince: Date)
    mutating func wordHeard(at: Date)
    mutating func recogniserLost()          // from now on always .keepGoing
    func verdict(at: Date) -> Verdict
}
```

- [ ] **Step 1: Add failing checks to `runLogicChecks()`**

```swift
for text in ["Hey Jarvis", "hey, jarvis!", "Hi Jarvis", "so hay Jarvis fix it"] {
    check("wakes on \"\(text)\"", WakePhrase.isIn(text))
}
for text in ["I asked Jarvis about it", "Hey Travis", "Hey, service is down", "jarvis", "they jarvis", ""] {
    check("does not wake on \"\(text)\"", !WakePhrase.isIn(text))
}
let t0 = Date(timeIntervalSince1970: 0)
func at(_ seconds: Double) -> Date { t0.addingTimeInterval(seconds) }
var watch = PauseWatch(listeningSince: t0)
check("4.9 s without a first word goes on", watch.verdict(at: at(4.9)) == .keepGoing)
check("5.1 s without a first word is nothing", watch.verdict(at: at(5.1)) == .heardNothing)
watch.wordHeard(at: at(3))
check("a pause of 1.9 s goes on", watch.verdict(at: at(4.9)) == .keepGoing)
check("a pause of 2.1 s stops", watch.verdict(at: at(5.1)) == .stop)
watch.recogniserLost()
check("a lost recogniser is not a pause", watch.verdict(at: at(60)) == .keepGoing)
```

- [ ] **Step 2:** Build with the `swiftc` line from `build.sh` into the scratchpad. Expected: "cannot find 'WakePhrase' in scope".
- [ ] **Step 3: Implement both types.** `isIn` lowercases, splits on anything but letters and `'`, and looks for `hey`, `hi` or `hay` directly before a word that starts with `jarvis`.
- [ ] **Step 4:** Build, then run `<binary> --logic-check`. Expected: `logic checks: PASS`, exit code 0.
- [ ] **Step 5:** Commit "Add the rules for the wake phrase and the pause that ends a dictation".

### Task 2: The listener, and the two risky questions

**Files:** Modify `main.swift`, `Info.plist`, `build.sh`.

**Interfaces:**
- Consumes: `WakePhrase.isIn`.
- Produces (all callbacks on the main queue):

```swift
final class WakeListener {
    enum Problem: Equatable { case notSupported, notAllowed, failed }
    var onPhrase: () -> Void
    var onWord: () -> Void                    // a new word, at any time
    var onProblem: (Problem) -> Void          // the listener has stopped itself
    private(set) var isRunning: Bool
    static var isSupported: Bool              // supportsOnDeviceRecognition for en-US
    static func requestPermission(_ done: @escaping (Bool) -> Void)  // speech, then microphone
    func start()                              // microphone; does nothing when running
    func start(file: URL)                     // for the check, at the speed of speech
    func stop()
}
```

- [ ] **Step 1:** `build.sh`: add `-framework Speech`. `Info.plist`: add `NSSpeechRecognitionUsageDescription` = `VoiceHitch listens for "Hey Jarvis" when you turn that option on. The sound is recognised on this Mac and is not sent anywhere.` Change the start of `NSMicrophoneUsageDescription` to `VoiceHitch records your voice while you dictate, and listens for "Hey Jarvis" if you turn that option on. Dictation uses the voice dictation of the provider you choose: …` (keep the provider list).
- [ ] **Step 2: Implement `WakeListener`.**
  - Renew the request every 50 s and replay the last 1.5 s of sound.
  - After the phrase, renew without replay, and ignore the phrase for 1 s.
  - Callbacks of an older request are ignored (a generation number).
  - Error 1110 means "no speech" and is normal: renew after 0.2 s. After any other error wait 1, 2, 4, 8, then 16 s; after the fifth in a row, stop and report `.failed`. A result resets the count.
  - Restart the engine on `AVAudioEngineConfigurationChange`.
- [ ] **Step 3: Add the flag `--wake-check <wav>`** to the entry point. It plays the file into the listener, writes `wake check: phrases N, words N, longest gap N.N s` to `helper.log` and exits. It never writes the words.
- [ ] **Step 4:** Run it on `build/wake-test/clips/`, with a separate `CLAUDE_DICTATE_HOME`, started through `open -n --env` so that macOS asks for permission as VoiceHitch. Expected phrases: `yes-alone` 12, `yes-one-breath` 6, `no` 0, `restart` 1.
- [ ] **Step 5: Question 1, other languages.** Make a clip of about 20 s of Hindi with `say -v Lekha` and run the check. If the longest gap is under 1.5 s, words are enough. If not, count a sound clearly louder than the room as a word too: over 10 dB above the quietest level of the last 10 s. Add a logic check for that rule, and note the result in the spec.
- [ ] **Step 6:** Run `--logic-check`. Commit "Listen for \"Hey Jarvis\" with Apple's recogniser on the Mac".

Question 2, two programs on one microphone, needs a real session and is Task 3, Step 6.

### Task 3: Start and stop a dictation by voice

**Files:** Modify `main.swift` (`Settings`, `AppDelegate`).

**Interfaces:**
- Consumes: `WakeListener`, `PauseWatch`.
- Produces: `Settings.wakePhrase: Bool` (key `wakePhrase`, default false); `private func startHandsFree(label: String, byVoice: Bool)`, which `startHandsFree(_ key:)` now calls.

- [ ] **Step 1: Menu item `Start with "Hey Jarvis"`** after `handsFreeItem`. Turning it on asks for permission first. If refused, it goes back to off and the pill says `Allow VoiceHitch under Speech Recognition in Privacy & Security`. If `isSupported` is false, the item is greyed out with the title `Start with "Hey Jarvis" (not available on this Mac)`.
- [ ] **Step 2: `onPhrase`** starts hands-free mode only if `mode == .idle`, `heldKey == nil` and `pendingStart == nil`.
- [ ] **Step 3: The pause.** Create the `PauseWatch` when `session.isListening` first becomes true in a voice-started recording. Play `NSSound(named: "Glass")` at that moment. Check the verdict every 0.25 s. `.stop` calls `stopHandsFree()`. `.heardNothing` calls `session.cancelRecording()`, and the `.cancelling` pill then says `Heard nothing` instead of "Too short…".
- [ ] **Step 4: Clean up in one place.** Where `render(_:)` sets `mode = .idle` after the session leaves recording, and in `stopHandsFree()`, drop the `PauseWatch` and the voice flag. If the option was turned off meanwhile, stop the listener there.
- [ ] **Step 5: Texts and failures.** The pill of a voice-started recording is `Hands-free: pause or tap Fn to stop`, with the real key name. `onProblem(.failed)` calls `recogniserLost()`, turns the option off and shows `"Hey Jarvis" stopped working. Turn it on again in the menu`.
- [ ] **Step 6: Question 2, by hand.** Run `./build.sh`. The user starts `build/VoiceHitch.app` from Finder. With Claude, Gemini and ChatGPT each: start by voice, say one sentence, pause. Expected: the full sentence is in the text box, without "Hey Jarvis" and without a word for the sound. If the sound shows up as a word, play it before the recording starts instead.
- [ ] **Step 7: By hand, with one provider.** Say nothing for 5 s; tap Fn to stop; say the phrase while Fn is held; turn the option off while recording; then double-tap Fn, pause for 4 s and check that the recording goes on.
- [ ] **Step 8:** Run `--logic-check`. Commit "Start hands-free mode with \"Hey Jarvis\" and stop it on a pause".

### Task 4: Lock, sleep, microphone change and the README

**Files:** Modify `main.swift` (`AppDelegate`), `README.md`.

**Interfaces (consumes):** `WakeListener.start()` and `stop()`, `Settings.wakePhrase`.

- [ ] **Step 1:** Stop listening on `com.apple.screenIsLocked` (distributed notification centre) and `NSWorkspace.willSleepNotification`. Start again on `com.apple.screenIsUnlocked`, and on `NSWorkspace.didWakeNotification` if the screen is not locked. Both only when the option is on.
- [ ] **Step 2:** In `inputChanged()`, restart the listener.
- [ ] **Step 3: By hand.** Lock the screen: the orange dot goes away, and it is back after unlock. Change the microphone: the phrase still works. Quit and reopen with the option on: it listens. With the option off: no orange dot and no permission question. With AirPods, if at hand: play music and compare the sound with the option on and off. If it gets worse, add the menu hint from the spec.
- [ ] **Step 4: `README.md`.** In "Use", describe the option with an example, the 2-second pause, the orange dot, that the sound stays on the Mac, and the Bluetooth result. Add the menu item to the list of menu items and the permission to "Install".
- [ ] **Step 5:** Run `--logic-check` and `./build.sh`. Commit "Stop listening while the Mac is locked and describe \"Hey Jarvis\"".

The version number and the release are not part of this plan.
