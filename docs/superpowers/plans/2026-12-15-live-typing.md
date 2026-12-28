# Type as you speak: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** While a dictation records, type each word Claude Code shows into the focused text box, and make the box equal the final text when the recording ends.

**Architecture:** `ClaudeSession` feeds every chunk of terminal output to a new `TerminalScreen` (a 30 × 110 cell model of the hidden terminal) and reports the input box text through `onLiveText`. A new `LiveTyper`, one per dictation, turns each new live text into key events. `AppDelegate.deliver` then reconciles the final text with what was typed.

**Tech Stack:** Swift 5, AppKit, CoreGraphics `CGEvent`, one file (`main.swift`), built with `swiftc` as in `build.sh`. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-15-live-typing-design.md`

## Global Constraints

- Everything stays in `main.swift`; follow its style (doc comments in plain English, `// MARK:` sections).
- Transcripts and live text are never logged. Captured speech is never committed.
- macOS 13 or later; no new frameworks.
- Pseudo-terminal size is 30 rows × 110 columns (`spawn`).
- Mid-recording fix: at most 40 characters deleted, same app in front, and no dictation key physically held. The end step has no 40-character limit.
- Only Latin-range text is typed live (`Translator.needsTranslation(text) == false`), because the screen model counts one cell per character.
- Key events: virtual key `0x31`, text in pieces of at most 20 UTF-16 units, flags cleared, tagged with `eventSourceUserData == Keys.tag`.
- Exact status texts: `"Focus changed. Copy the full text here"`, `"Final text differs. Copy it here"`, menu item `"Type as you speak"`.
- Setting off, or Accessibility not granted, gives exactly today's behaviour.

## Review Focus

1. An escape sequence or a UTF-8 character split across two `read` calls: the screen must come out the same as with one read. (Task 1 check: feed byte by byte.)
2. The input box without a level-meter glyph (placeholder, "Transcribing…", the submitted prompt): must never count as live text, so nothing is typed or deleted from it. (Task 1 check.)
3. Output past the last row scrolls the screen: the box must still be found. (Task 1 check.)
4. Final text shorter than, or different from, the typed text; and no final text at all: only this dictation's characters are deleted, and nothing is lost. (Task 3 check on `LiveTyper.edit`; Task 4 code path.)
5. The app's own key events reaching its `keyDown` monitor: must not cancel the recording or dirty a Shift tap. (Task 4; needs the hands-on test in Task 5.)

---

### Task 1: `TerminalScreen`

**Files:** Modify `main.swift` (new `// MARK: - Terminal screen model` section before `// MARK: - Hidden Claude Code session`; new `runLogicChecks()` next to `runSelfTest`; entry point).

**Interfaces (produces):**

```swift
struct TerminalScreen {
    init(rows: Int, columns: Int)
    mutating func feed(_ bytes: [UInt8])          // keeps parser and UTF-8 state between calls
    mutating func reset()
    var lines: [String] { get }                    // each row, trailing spaces removed
    /// The text of the input box (between the last two rule rows), and
    /// whether it ended with a level-meter glyph (U+2581…U+2588).
    func inputBox() -> (text: String, recording: Bool)?
}
func runLogicChecks() -> Bool                      // prints one line per failed check
```

- [ ] Step 1: write `runLogicChecks()` with checks that fail to compile or fail: (a) the sequence `ESC[2D ESC[3B \r ESC[2C ESC[3A` style word append gives `"Hello. Can"` with `recording == true`; (b) the same bytes fed one at a time give the same `lines`; (c) a box with no meter glyph gives `recording == false`; (d) a box wrapped over three lines (`❯\u{A0}one`, `  two`, `  three▃`) gives `"one two three"`; (e) 40 line feeds scroll and the box is still found; (f) erase-in-line and erase-in-display clear cells.
- [ ] Step 2: add `--logic-check` to the entry point: `exit(runLogicChecks() ? 0 : 1)`. Build (`swiftc -swift-version 5 main.swift -framework AppKit -framework AVFoundation -framework Carbon -framework CoreAudio -framework ServiceManagement -o <scratch>/cd`), run, expect FAIL.
- [ ] Step 3: implement `TerminalScreen`. Parser states: ground, escape, CSI (parameters and final byte), OSC (until BEL or `ESC \`), charset (`ESC (` plus one byte). CSI handled: `A B C D G H K J`; everything else ignored. `\n` at the last row scrolls; cursor moves clamp to the grid.
- [ ] Step 4: build, run `--logic-check`, expect exit 0.

### Task 2: live text out of `ClaudeSession`

**Files:** Modify `main.swift` (`ClaudeSession`, `runSelfTest`).

**Interfaces (produces):** `var onLiveText: ((String) -> Void)?` (main queue, only while `state == .recording`, only when the text changed and the box is `recording`); `private(set) var promptRead: String?` (the box text read just before `submitTyped` presses Enter; self-test only).

- [ ] Step 1: in `runSelfTest`, also require `session.promptRead == phrase` for each phrase (the long phrase wraps over about ten lines). Run `CLAUDE_DICTATE_HOME=<scratch>/home <scratch>/cd --selftest --approve-trust`; expect `RESULT: FAIL`.
- [ ] Step 2: feed `terminal` in `drain()`, reset it wherever `screen.removeAll()` runs, fire `onLiveText`, set `promptRead` in `submitTyped`.
- [ ] Step 3: rerun the self-test; expect `RESULT: PASS`.

### Task 3: `Keys` and `LiveTyper`

**Files:** Modify `main.swift` (new `// MARK: - Typing as you speak` section after the focus check).

**Interfaces (produces):**

```swift
enum Keys {
    static let tag: Int64
    static func type(_ text: String)
    static func backspace(_ count: Int)
    static func isOurs(_ event: NSEvent) -> Bool
}
final class LiveTyper {
    enum Freeze { case none, focus, other }
    init(enabled: Bool)
    private(set) var typed: String
    private(set) var freeze: Freeze
    /// Characters to delete from the end of `typed` and text to add, or nil
    /// when more than `maxDelete` characters would have to go.
    static func edit(from typed: String, to target: String, maxDelete: Int?) -> (delete: Int, insert: String)?
    func update(_ live: String, keyHeld: Bool)   // types, fixes or freezes
    func stop(_ reason: Freeze)                  // freezes if not frozen yet
    var focusLost: Bool { get }                  // frozen by focus, or the app in front is not the one typed into
    func replace(with target: String) -> String? // backspaces to the common start; returns the text still to add, nil if not allowed
    func removeAll()                             // cancelled recording
}
```

- [ ] Step 1: add `edit` checks to `runLogicChecks()`: append (`"a b"` → `"a b c"` = delete 0, insert `" c"`), rewrite within the limit, rewrite over the limit (nil), shorter target (delete only), equal (0, `""`), an accented character counts as one. Build, expect FAIL.
- [ ] Step 2: implement `Keys` and `LiveTyper`. Build, run `--logic-check`, expect exit 0.

### Task 4: wire into `AppDelegate`

**Files:** Modify `main.swift` (`Settings`, `AppDelegate`: menu, `installKeyMonitors`, `shiftChanged`, `newDictation`, `render`, `deliver`, `rephrase`, `paste`).

- [ ] Step 1: `Settings.liveTyping` (UserDefaults key `liveTyping`, default true) and the menu item after "Translate to English".
- [ ] Step 2: the `keyDown` monitor ignores `Keys.isOurs(event)`.
- [ ] Step 3: `newDictation()` makes `typer = LiveTyper(enabled: Settings.liveTyping && AXIsProcessTrusted() && polishing == 0)`; `session.onLiveText` calls `typer.update(_:keyHeld:)`; a Shift tap that turns rephrase on calls `typer.stop(.other)`; `render(.cancelling)` calls `typer.removeAll()`.
- [ ] Step 4: `deliver`, `rephrase` and the translate branch go through a new `place(_ final: String, note: String?, dictation: Int, typer: LiveTyper?)` that follows the spec's end rules; `polishing` counts running translate and rephrase calls; `paste` gains `full: String? = nil` for `lastTranscript` and the box text.
- [ ] Step 5: build; `--logic-check` exit 0; self-test `RESULT: PASS`.

### Task 5: docs, full build, hands-on test

- [ ] Step 1: README "How it works" and "Use"; spec: note that non-Latin text is never typed live and that a mid-recording fix waits while a dictation key is held.
- [ ] Step 2: `./build.sh`; run `build/ClaudeDictate.app` and dictate into TextEdit, Slack, Chrome and a terminal, with hold and hands-free; switch apps mid-dictation; tap Shift for rephrase; cancel with a short press.
