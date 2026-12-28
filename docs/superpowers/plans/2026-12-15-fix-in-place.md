# Fix In Place Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** When a dictation ends and the final text differs from the typed text, delete and retype only the parts that differ.

**Architecture:** A pure word comparison (`LiveTyper.fixes`) lists the changed parts. A new first step in `LiveTyper.finish` applies the parts that do not reach the end of the typed text with arrow keys, Backspace and typing, then today's end logic runs unchanged. All of it stays in `main.swift`.

**Tech Stack:** Swift 5, AppKit, CGEvent. Checks run with `<binary> --logic-check`.

**Spec:** `docs/superpowers/specs/2026-12-15-fix-in-place-design.md`

## Global Constraints

- The in-place step is skipped when it would delete more than half of what 0.9.1 deletes, when there are more than 12 inner parts, or when a dictation key is physically held.
- With no inner parts the end step is exactly 0.9.1.
- Log lines hold numbers only, never dictated text.
- No Claude attribution in commits. Version commit changes only `Info.plist`.

## Review Focus

- Final text equal to typed text except one word in the middle: only that word changes, cursor ends at the end.
- Extra phrase at the very start of the typed text (measured case): deleted alone.
- Rephrased or translated final text: falls back to delete and paste, as 0.9.1.
- An accented letter in unchanged text: one arrow key per character. (Emoji are never typed live.)
- A change in the middle plus missing words at the end: the middle is fixed, the end words come back as `.add`.

---

### Task 1: Compare the texts

**Files:** Modify `main.swift` (`LiveTyper`, `runLogicChecks`).

**Interfaces:**
- Produces: `struct LiveTyper.Fix: Equatable { let start: Int; let delete: Int; let insert: String }` and `static func fixes(from typed: String, to final: String) -> [Fix]`, parts in order of `start`, counted in characters.

- [ ] Step 1: add checks in `runLogicChecks()`:
  - `fixes("a b c", "a b c")` is empty.
  - `fixes("a b", "a b c")` is `[Fix(3, 0, " c")]`.
  - `fixes("send it to their team", "send it to there team")` is `[Fix(14, 2, "re")]`.
  - `fixes("never mind, the rest", "never mind. The rest")` is `[Fix(10, 3, ". T")]`.
  - `fixes("data we're live I had one. All right. Okay", "I had one. Okay")` is `[Fix(0, 16, ""), Fix(27, 11, "")]`.
- [ ] Step 2: build and run `--logic-check`; expect a compile error for `fixes`.
- [ ] Step 3: implement: split both texts into runs of spaces and runs of other characters, longest common subsequence of the runs, join changed parts that have only spaces between them, cut equal characters off both ends of each part.
- [ ] Step 4: `--logic-check` prints `logic checks: PASS`.

### Task 2: Apply the parts in `finish`

**Files:** Modify `main.swift` (`Keys`, `LiveTyper`, `Desk`, `AppDelegate.place`, `runLogicChecks`).

**Interfaces:**
- Consumes: `LiveTyper.fixes`.
- Produces: `Keys.move(_ count: Int)` (negative is Left Arrow), `World.move: (Int) -> Void`, `finish(with final: String, held: DictationKey? = nil) -> Ending`, `Ending.add(String, keys: Int)` (was `deleted:`; now every key sent in the end step), `private(set) var endNote: String?` on `LiveTyper` (numbers only; `place` logs it), `static let maxParts = 12`.

- [ ] Step 1: give `Desk` a `caret` and a `moves` counter; `type` inserts at the caret, `backspace` deletes before it. Add checks:
  - Measured case: box ends as the final text, `caret == box.count`, `backspaces` is the sum of the two parts, result `.done`.
  - Middle change plus missing end words: result `.add(rest, keys:)` with the middle already fixed in the box.
  - Wholly different final text: `moves == 0` and the result is what 0.9.1 gives.
  - 13 inner parts: `moves == 0`.
  - `held: .fn`: `moves == 0`.
  - Unchanged text with `é` after the change: box and caret correct.
- [ ] Step 2: build; expect compile errors.
- [ ] Step 3: implement the step in `finish`, `Keys.move`, the `isOurs` arrow fallback, the settle time, and the log line in `place`.
- [ ] Step 4: `--logic-check` prints `logic checks: PASS`.

### Task 3: `--fix-check`, README, release

**Files:** Modify `main.swift` (entry point), `README.md`, `Info.plist`.

- [ ] Step 1: `--fix-check` waits 3 seconds, types a sample text into the text box in front, waits 1 second, runs the end step towards a sample final text with two inner changes and one change at the end, and prints the numbers.
- [ ] Step 2: run it against a native text view, a Chromium text area and a terminal prompt; the box must hold the final text.
- [ ] Step 3: README: one sentence in the live typing notes.
- [ ] Step 4: `--logic-check` and `--selftest --approve-trust` pass on the release build; commit; version commit 0.9.2 (build 23); `./build.sh`; push; `gh release create v0.9.2`.
