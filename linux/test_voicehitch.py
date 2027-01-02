"""Checks that need neither an AI tool nor a microphone: python3 linux/test_voicehitch.py"""

import ast
import asyncio
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(tempfile.mkdtemp(prefix="voicehitch-test-"))
os.environ.update(XDG_CONFIG_HOME=f"{ROOT}/config", XDG_STATE_HOME=f"{ROOT}/state", XDG_RUNTIME_DIR=f"{ROOT}/run")
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("voicehitch", str(HERE / "voicehitch"))
vh = importlib.util.module_from_spec(importlib.util.spec_from_loader("voicehitch", loader))
loader.exec_module(vh)

RULE = "─" * 110
HINT = "> Auto mode: edits & safe commands auto-approved (shift+tab to cycle)"
TO_BOX = "\x1b[3A\r\x1b[2C"


def screen(text):
    result = vh.Screen(30)
    result.feed(text.encode())
    return result


def gemini(status, box=HINT):
    return f"{RULE}\r\n{box}\r\n{RULE}\r\n{status}\r\n? for shortcuts\r"


class ScreenTests(unittest.TestCase):
    """The same screens as in the logic checks of main.swift."""

    def test_control_sequences(self):
        for text, lines in [
            ("abcdef\r\x1b[3C\x1b[K", ["abc"]),
            ("abc\r\nxyz\x1b[2J", ["", ""]),
            ("\x1b[2;3Hx\x1b[1;5Hy\x1b[2Gz", [" z  y", "  x"]),
            ("\x1b]0;✳ Claude\x07a\x1b(Bb\x1b[?25lc", ["abc"]),
            ("x" * 110 + "\r\ny", ["x" * 110, "y", ""]),
            ("abcdef\r\x1b[2C\x1b[3X", ["ab   f"]),
            ("a\r\nb\x1bMc", ["ac", "b"]),
            ("a\tb\x1b[Ic", ["a       b       c"]),
            ("\x1b[17G\x1b[Zx", ["        x"]),
            ("ab\x1b[3b", ["abbbb"]),
            ("abcd\r\x1b[2@\x1b[3P", ["bcd"]),
            ("a\r\nb\r\nc\x1b[2;1H\x1b[L\x1b[1;1H\x1b[M", ["", "b", "c"]),
            ("ab\r\ncd\r\nef\x1b[2;1H\x1b[J", ["ab", "", ""]),
            ("ab\r\ncd\r\nef\x1b[2;1H\x1b[1J", ["", " d", "ef"]),
            ("a\r\nb\r\nc\r\nd\x1b[2;3r\x1b[3;1H\nx\x1b[r\x1b[4;2Hy", ["a", "c", "x", "dy"]),
            ("a\r\nb\r\nc\r\nd\x1b[2;3r\x1b[2;1H\x1bMx", ["a", "x", "b", "d"]),
            ("a\r\nb\r\nc\r\nd\x1b[1;3r\x1b[2;1H\x1b[L\x1b[4;1H\x1b[L", ["a", "", "b", "d"]),
        ]:
            with self.subTest(text=text[:40]):
                self.assertEqual(screen(text).lines[:len(lines)], lines)

    def test_scrolling_keeps_the_size(self):
        scrolled = screen("line\r\n" * 40 + "end")
        self.assertEqual((len(scrolled.lines), scrolled.lines[-1]), (30, "end"))

    def test_gemini_dictation(self):
        connecting = gemini("  Connecting... esc to cancel") + TO_BOX
        spoken = (gemini("\x1b[33m○\x1b[m Recording \x1b[94m00:02\x1b[m  enter or f5 to insert") + TO_BOX
                  + "\x1b[?25lCan you\x1b[K\x1b[?25h")
        finishing = (spoken + "\x1b[?25l\r\n\n  Finishing up... \x1b[2menter or f5\x1b[m\x1b[2A\r\x1b[9C\x1b[?25h"
                     "\x1b[?25l check the\x1b[?25h")
        finished = (finishing + "\x1b[?25l bill?\x1b[?25h"
                    "\x1b[?25l\r\n\n\n\x1b[J\x1bM\x1b[90m? for shortcuts\x1b[m\x1b[68X\x1b[2A\r\x1b[25C\x1b[?25h")
        for text, box in [(connecting, ("", "connecting")), (spoken, ("Can you", "recording")),
                          (finishing, ("Can you check the", "finishing")),
                          (finished, ("Can you check the bill?", "idle"))]:
            self.assertEqual(screen(text).gemini_box(), box)
        self.assertTrue(screen(finishing + "\x1b[?25l").cursor_hidden)
        self.assertFalse(screen(finishing).cursor_hidden)
        # A read can end anywhere, also inside a character or a sequence.
        by_byte = vh.Screen(30)
        for byte in finished.encode():
            by_byte.feed(bytes([byte]))
        self.assertEqual(by_byte.lines, screen(finished).lines)

    def test_gemini_makes_room_by_scrolling(self):
        """What the Antigravity CLI 1.6.4 draws on F5 when its box is at the bottom."""
        full = screen("\r\n" * 26 + f"{RULE}\r\n{HINT}\r\n{RULE}\r\n? for shortcuts\x1b[28;3H")
        full.feed("\x1b[7;29r\x1b[29;1H\n\x1b[;r\x1b[29;3HConnecting...\x1b[27;3H".encode())
        self.assertEqual(full.gemini_box(), ("", "connecting"))
        full.feed("\r\n\n● Recording 00:00\x1b[27;3H".encode())
        self.assertEqual(full.gemini_box(), ("", "recording"))

    def test_claude_box(self):
        def box(text, cursor):
            return screen(f"▐▛███▛█\r\n{RULE}\r\n{text}\r\n{RULE}\r\n  auto mode on\x1b[?25{cursor}").claude_box()

        self.assertEqual(box("❯\xa0▁", "l"), ("", "recording"))
        self.assertEqual(box("❯\xa0And so, my\r\n  fellow▆", "l"), ("And so, my fellow", "recording"))
        self.assertEqual(box("❯\xa0And so, my fellow", "h")[1], "idle")
        self.assertEqual(box("❯\xa0Try it", "l")[1], "idle")
        self.assertIsNone(screen("▐▛███▛█").claude_box())

    def test_gemini_box_text(self):
        self.assertEqual(screen(gemini("", "> one\r\n  two") + TO_BOX + "\x1b[3C").gemini_box(), ("one two", "idle"))
        self.assertEqual(screen(gemini("", "> Recording this") + TO_BOX + "\x1b[14C").gemini_box()[1], "idle")
        self.assertIsNone(screen("just text").gemini_box())
        self.assertIsNone(screen(gemini("", "❯ Try it")).gemini_box())


class PolishTests(unittest.TestCase):
    def test_prompts_match_the_mac_app(self):
        source = (HERE.parent / "main.swift").read_text()

        def prompt(after):
            start = source.index('"""\n', source.index(after)) + 4
            end = source.index('"""', start)
            indent = end - source.rindex("\n", 0, end) - 1
            text = "".join(line[indent:] if line.strip() else line for line in source[start:end].splitlines(True))
            return ast.literal_eval('"""\\\n' + text.replace("\\(language)", "{language}") + '"""').removesuffix("\n")

        self.assertEqual(vh.TRANSLATE_PROMPT, prompt("static let instructions"))
        self.assertEqual(vh.REPHRASE_PROMPT, prompt("static func instructions(toEnglish"))
        joined = re.sub(r'"\s*\+ "', "", source)
        for text in vh.REPHRASE_LANGUAGE.values():
            self.assertIn(f'"{text}"', joined)

    def test_answers(self):
        good = b'{"event":"step_update"}\n{"event":"result","result":{"status":"SUCCESS","structured_output":{"text":" Hi. "}}}'
        for provider, output, answer in [
            (vh.Provider.GEMINI, good, "Hi."),
            (vh.Provider.GEMINI, b'{"event":"result","result":{"status":"ERROR"}}', None),
            (vh.Provider.CLAUDE, b'{"is_error":false,"structured_output":{"text":"Hi."}}', "Hi."),
            (vh.Provider.CLAUDE, b'{"is_error":true,"structured_output":{"text":"Hi."}}', None),
            (vh.Provider.CLAUDE, b"not json", None),
        ]:
            self.assertEqual(vh.polish_answer(provider, output, "text"), answer)

    def test_only_other_scripts_need_translation(self):
        self.assertTrue(vh.needs_translation("इस code को"))
        self.assertFalse(vh.needs_translation("Café “naïve” – 5 €"))


class SettingsTests(unittest.TestCase):
    def test_round_trip_and_bad_files(self):
        path = ROOT / "settings" / "config.json"
        settings = vh.Settings(path)
        self.assertEqual((settings.provider, settings.translate), (vh.Provider.CLAUDE, False))
        self.assertFalse(settings.voice)  # An open microphone is a choice.
        settings.provider, settings.translate, settings.voice = vh.Provider.GEMINI, True, True
        settings.save()
        again = vh.Settings(path)
        self.assertEqual((again.provider, again.translate, again.voice), (vh.Provider.GEMINI, True, True))
        for bad in ("", "[]", '{"provider": "other", "translate": "yes"}'):
            path.write_text(bad)
            self.assertEqual(vh.Settings(path).provider, vh.Provider.CLAUDE)
            self.assertFalse(vh.Settings(path).translate)


# Stands in for Claude Code: Space starts and stops a recording, a level meter shows
# while it runs, and the hook's file gets the words. FAKE_MODE changes one thing:
# quit      it ends during a recording
# trust, imports  it asks first; like the real tool, it draws a question before it
#           listens, so keys pressed in the first moments are lost
# silence   the first recording stops by itself, and its words stay in the box until Enter
# slow      words arrive 1.6 s after a recording ends
# self-stop both: the first recording stops by itself, and its words arrive later
FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, select, sys, termios, time, tty
if sys.argv[1] == "auth":
    print(json.dumps({"loggedIn": os.environ.get("FAKE_MODE") != "signed-out", "authMethod": "claude.ai"}))
    sys.exit()
mode = os.environ.get("FAKE_MODE")
tty.setraw(0)
def ask(question):
    os.write(1, question)
    time.sleep(1)
    termios.tcflush(0, termios.TCIFLUSH)
if mode == "imports":
    ask(b"Allow external CLAUDE.md file imports? No, disable external imports")
    if os.read(0, 1) != b"\r":
        sys.exit()
if mode == "trust":
    ask(b"No, exit / Yes, I trust this folder")
    if os.read(0, 3) != b"\x1b[B":  # Enter alone means "No".
        sys.exit()
    os.write(1, b"> Yes, I trust this folder")
    if os.read(0, 1) != b"\r":
        sys.exit()
rule = "─" * 110
def draw():
    box = f"\x1b[?25lhearing {count}▅" if recording else "\x1b[?25h"
    os.write(1, f"\x1b[H\x1b[J▐▛███▛█\r\n{rule}\r\n❯ {box}\r\n{rule}".encode())
def switch(on):
    global recording, since, count
    recording, since = on, time.monotonic()
    count += on
    with open(os.environ["FAKE_LOG"], "a") as log:
        log.write("on " if on else "off ")
    draw()
recording, since, count, box = False, 0, 0, None
due = []
draw()
while True:
    ready = select.select([0], [], [], 0.02)[0]
    now = time.monotonic()
    if recording and count == 1 and mode in ("silence", "self-stop") and now - since > 1:
        switch(False)
        if mode == "silence":
            box = "dictation 1"
        else:
            due.append((now + 1.6, "dictation 1"))
    for when, words in [item for item in due if now >= item[0]]:
        due.remove((when, words))
        out = os.environ["DICTATION_OUT"]
        with open(out + ".tmp", "w") as file:
            json.dump({"prompt": words}, file)
        os.rename(out + ".tmp", out)
    for key in os.read(0, 100) if ready else b"":
        if key == 13 and box:
            due.append((now, box))
            box = None
        if key != 32:
            continue
        switch(not recording)
        if recording and mode == "quit":
            sys.exit()
        if not recording:
            due.append((now + (1.6 if mode == "slow" else 0), f"dictation {count}"))
'''


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        bin_dir = Path(tempfile.mkdtemp(dir=ROOT))
        (bin_dir / "claude").write_text(FAKE_CLAUDE)
        (bin_dir / "claude").chmod(0o755)
        path = os.environ["PATH"]
        self.addCleanup(os.environ.update, PATH=path)
        self.addCleanup(os.environ.pop, "FAKE_MODE", None)
        self.log = bin_dir / "log"
        os.environ["FAKE_LOG"] = str(self.log)
        os.environ["PATH"] = f"{bin_dir}:{path}"
        self.heard, self.states, self.words = [], [], []
        self.session = vh.Session(vh.Provider.CLAUDE, lambda: self.states.append(self.session.state),
                                  lambda text, reason: self.heard.append(text), self.words.append)

    async def asyncTearDown(self):
        self.session.stop()

    async def reach(self, state):
        async with asyncio.timeout(10):
            while self.session.state is not state:
                await asyncio.sleep(0.02)

    async def test_dictations(self):
        session = self.session
        session.start()
        self.assertFalse(session.begin())
        await self.reach(vh.State.READY)

        self.assertTrue(session.begin())
        await asyncio.sleep(1)
        session.end()
        await self.reach(vh.State.READY)
        self.assertEqual((self.heard, self.words), (["dictation 1"], ["hearing 1"]))

        # A tap is thrown away, and a press that follows at once still records.
        # The first tap ends before the tool was told to record, the second after.
        for tap, words in ((0, "dictation 2"), (0.3, "dictation 4")):
            session.begin()
            await asyncio.sleep(tap)
            session.end()
            self.assertIs(session.state, vh.State.CANCELLING)
            self.assertTrue(session.begin())
            await self.reach(vh.State.RECORDING)
            await asyncio.sleep(1)
            session.end()
            await self.reach(vh.State.READY)
            self.assertEqual(self.heard[-1], words)
        self.assertEqual(len(self.heard), 3)

    async def record(self, mode, seconds):
        os.environ["FAKE_MODE"] = mode
        self.session.start()
        await self.reach(vh.State.READY)
        self.session.begin()
        await asyncio.sleep(seconds)

    async def test_the_tool_stops_by_itself(self):
        await self.record("silence", 1.5)
        await self.reach(vh.State.READY)
        self.assertEqual((self.heard, self.log.read_text()), (["dictation 1"], "on off "))

    async def test_stop_after_the_tool_stopped_by_itself(self):
        await self.record("self-stop", 1.3)
        self.assertIs(self.session.state, vh.State.RECORDING)
        self.session.end()
        await self.reach(vh.State.READY)
        self.assertEqual((self.heard, self.log.read_text()), (["dictation 1"], "on off "))

    async def test_cancelled_words_do_not_reach_the_next_recording(self):
        await self.record("slow", 1)
        self.session.cancel()
        self.session.begin()
        await self.reach(vh.State.RECORDING)
        await asyncio.sleep(2)
        self.assertIs(self.session.state, vh.State.RECORDING)
        self.session.end()
        await self.reach(vh.State.READY)
        self.assertEqual((self.heard, self.log.read_text()), (["dictation 2"], "on off on off "))

    async def test_restarts_when_the_tool_ends(self):
        os.environ["FAKE_MODE"] = "quit"
        self.session.start()
        await self.reach(vh.State.READY)
        self.session.begin()
        await self.reach(vh.State.STOPPED)
        await self.reach(vh.State.READY)

    async def test_trust(self):
        os.environ["FAKE_MODE"] = "trust"
        for early in (False, True):
            with self.subTest(early=early):
                self.states.clear()
                self.session.start()
                if not early:
                    await self.reach(vh.State.NEEDS_TRUST)
                self.assertTrue(self.session.trust())
                await self.reach(vh.State.READY)
                self.assertEqual(vh.State.NEEDS_TRUST in self.states, not early)
        self.assertFalse(self.session.trust())

    async def test_imports_question(self):
        os.environ["FAKE_MODE"] = "imports"
        self.session.start()
        await self.reach(vh.State.READY)

    async def test_signed_out(self):
        os.environ["FAKE_MODE"] = "signed-out"
        self.session.start()
        await self.reach(vh.State.NOT_SIGNED_IN)
        self.assertIn("claude auth login", self.session.problem)


class VoiceTests(unittest.TestCase):
    def started(self, *heard):
        """Whether these (time, utterance, words) start a dictation within 2 seconds of the last."""
        watch, at, started = vh.StartWatch(), 0, False
        for time, utterance, words in heard + ((heard[-1][0] + 2, None, None),):
            while at < time:
                started = watch.heard(at) or started
                at = round(at + 0.1, 1)
            if words:
                watch.words(utterance, words.split(), time)
        return started

    def test_start_phrase(self):
        for name, (expected, heard) in {
            "alone": (True, [(1, 0, "start"), (1.3, 0, "start dictation")]),
            "after a silence": (True, [(1, 0, "[unk]"), (2, 1, "start"), (2.3, 1, "start dictation")]),
            "stop": (False, [(1, 0, "stop dictation")]),
            "in a sentence": (False, [(1, 0, "[unk]"), (1.5, 0, "[unk] start dictation")]),
            "just after other words": (False, [(1, 0, "[unk]"), (1.5, 1, "start dictation")]),
            "more words follow": (False, [(1, 0, "start dictation"), (1.5, 0, "start dictation [unk]")]),
            "more words follow after a split": (False, [(1, 0, "start dictation"), (1.6, 1, "[unk]")]),
        }.items():
            with self.subTest(name):
                self.assertEqual(self.started(*heard), expected)

    def test_pause(self):
        go, paused, phrase, nothing = (vh.Verdict.GO_ON, vh.Verdict.PAUSED, vh.Verdict.STOP_PHRASE,
                                       vh.Verdict.HEARD_NOTHING)
        for words, checks in [
            ("", [(9.9, go), (10, nothing)]),
            ("fix the bug", [(5.9, go), (6, paused)]),
            ("fix it because", [(15.9, go), (16, paused)]),
            ("fix it stop dictation", [(1.6, go), (1.7, phrase)]),
        ]:
            watch = vh.PauseWatch(0)
            watch.words(0, ["start"], 0.5)  # The sound that says "speak now".
            if words:
                watch.words(0, words.split(), 1)
            for now, expected in checks:
                with self.subTest(words=words, now=now):
                    self.assertIs(watch.verdict(now), expected)

        watch = vh.PauseWatch(0)
        watch.words(0, ["stop"], 1)
        watch.words(1, ["dictation"], 2)  # Said slowly, so the recogniser split it.
        self.assertIs(watch.verdict(2.7), phrase)
        watch.words(1, ["dictation", "at", "noon"], 2.8)
        self.assertIs(watch.verdict(4), go)
        self.assertEqual([watch.countdown(now) for now in (4, 4.9, 5.9, 7.7)], [None, 3, 2, 1])
        watch.lost = True
        self.assertEqual((watch.verdict(60), watch.countdown(7)), (go, None))

        watch = vh.PauseWatch(0)
        watch.tool_heard(8)  # Words that only the AI tool understood.
        self.assertIs(watch.verdict(11), go)

    def test_stop_phrase_leaves_the_text(self):
        for text, rest in {"Fix the bug. Stop dictation.": "Fix the bug.", "Fix it, start the dictation": "Fix it",
                           "Stop dictation": "", "Stop dictation at noon": "Stop dictation at noon"}.items():
            self.assertEqual(vh.without_stop_phrase(text), rest)


class PillTests(unittest.TestCase):
    def test_what_it_says(self):
        for expected, state in {
            "waiting: Wait…": dict(listening=False, hands_free=True, hint=True),
            "voice:": dict(listening=True, hands_free=False),
            "voice: Press [Alt + Space] to stop": dict(listening=True, hands_free=True, hint=True),
            "voice: [Alt + Space] ✦ Rephrase": dict(listening=True, hands_free=True, rephrase=True),
            "resting: Stopping in 3": dict(listening=True, hands_free=True, hint=True, pause=3, left=20),
            "voice: 0:09 left [Alt + Space]": dict(listening=True, hands_free=True, left=9),
        }.items():
            pill = vh.recording_pill(**state)
            words = [f"[{text}]" if kind == "key" else text for kind, text in pill["items"]]
            self.assertEqual(" ".join([pill["bars"] + ":"] + words), expected)

    def test_bars_follow_the_voice(self):
        for name, quiet, voice in (("quiet microphone", -62, -45), ("noisy room", -35, -15)):
            with self.subTest(name):
                scale = vh.VoiceScale()
                for step in range(100):
                    scale.height(quiet, step * 0.04)
                loud = [scale.height(voice, 4 + step * 0.04) for step in range(10)][-1]
                self.assertEqual((loud, scale.height(quiet, 4.5)), (1, 0))


class FakeSession:
    provider, problem, listening = vh.Provider.CLAUDE, None, True

    def __init__(self, state):
        self.state = state

    def begin(self):
        return True

    def end(self):
        pass


class DaemonTests(unittest.IsolatedAsyncioTestCase):
    async def test_queued_hands_free_recording_has_a_limit(self):
        daemon = vh.Daemon()
        daemon.session = FakeSession(vh.State.CANCELLING)
        daemon.command("toggle")
        daemon.session.state = vh.State.READY
        daemon.render()
        daemon.session.state = vh.State.RECORDING
        daemon.render()
        self.assertIsNotNone(daemon.limit)
        daemon.session.state = vh.State.TRANSCRIBING
        daemon.render()
        self.assertIsNone(daemon.limit)

    async def test_the_menu_shows_a_changed_setting(self):
        daemon = vh.Daemon()
        daemon.session = FakeSession(vh.State.READY)
        for value, expected in (("on", True), ("off", False)):
            daemon.command("translate", value)
            self.assertIs(json.loads(vh.BAR.read_text())["translate"], expected)

    async def voice_dictation(self, *heard):
        """Starts one by voice and hears these words. Returns what the session was told and the text."""
        daemon, told, texts = vh.Daemon(), [], []
        daemon.session = session = FakeSession(vh.State.READY)
        session.end = lambda: told.append("end")
        session.cancel = lambda: told.append("cancel")
        daemon.listener.hears = True
        daemon.begin(hands_free=True, by_voice=True)
        session.state = vh.State.RECORDING
        daemon.render()
        await asyncio.sleep(0.05)
        daemon.pause.since -= 20 if not heard else 1
        for words in heard:
            daemon.voice_words(0, words.split())
        await asyncio.wait_for(daemon.limit, 3)
        session.state = vh.State.TRANSCRIBING
        daemon.render()
        daemon.finish = lambda text, rephrase: asyncio.sleep(0, texts.append(text))
        daemon.transcribed("Fix it. Stop dictation.", None)
        self.assertFalse(daemon.listener.dictating)
        return told, texts

    async def test_dictation_by_voice(self):
        self.assertEqual(await self.voice_dictation("fix it stop dictation"), (["end"], ["Fix it."]))
        told, _ = await self.voice_dictation()
        self.assertEqual(told, ["cancel"])

    async def test_the_microphone_closes_while_the_screen_is_locked(self):
        folder = Path(tempfile.mkdtemp(dir="/tmp"))  # A socket path must be short.
        self.addCleanup(shutil.rmtree, folder)
        (folder / "hypr" / "test").mkdir(parents=True)
        before = {name: os.environ.get(name, "") for name in ("XDG_RUNTIME_DIR", "HYPRLAND_INSTANCE_SIGNATURE")}
        self.addCleanup(os.environ.update, before)
        os.environ.update(XDG_RUNTIME_DIR=str(folder), HYPRLAND_INSTANCE_SIGNATURE="test")
        locked = False

        async def hyprland(reader, writer):
            await reader.read(100)
            writer.write(b'{"locked": %s}' % (b"true" if locked else b"false"))
            writer.close()

        daemon, calls = vh.Daemon(), []
        daemon.settings.voice = True
        daemon.listener.start = lambda: calls.append("open")
        daemon.listener.stop = lambda: calls.append("closed")
        async with await asyncio.start_unix_server(hyprland, folder / "hypr" / "test" / ".socket.sock"):
            watch = asyncio.create_task(daemon.watch_voice())
            await asyncio.sleep(0.5)
            locked = True
            await asyncio.sleep(2)
            watch.cancel()
        self.assertEqual(calls, ["open", "closed"])

    async def test_the_pill_replaces_the_on_screen_display(self):
        daemon = vh.Daemon()
        daemon.meter.start = lambda: None
        daemon.session = FakeSession(vh.State.RECORDING)
        daemon.render()
        self.assertEqual(daemon.desktop.message[0], "Recording…")
        path = ROOT / "pill"
        async with await asyncio.start_unix_server(daemon.answer, path):
            reader, writer = await asyncio.open_unix_connection(path)
            writer.write(b'["watch"]\n')

            async def told():
                return json.loads(await asyncio.wait_for(reader.readline(), 2))

            # One that connects during a recording shows it at once.
            self.assertEqual((await told())["bars"], "voice")
            self.assertIsNone(daemon.desktop.message)
            daemon.session.state = vh.State.TRANSCRIBING
            daemon.render()
            self.assertEqual((await told())["bars"], "working")
            self.assertIsNone(daemon.desktop.message)
            daemon.desktop.hide()
            self.assertEqual(await told(), {})
            writer.close()
            await asyncio.sleep(0.1)
            daemon.render()
            self.assertEqual(daemon.desktop.message[0], "Transcribing…")

    async def test_a_key_dictation_ignores_pauses(self):
        daemon = vh.Daemon()
        daemon.session = FakeSession(vh.State.READY)
        daemon.listener.hears = True
        daemon.command("toggle")
        daemon.session.state = vh.State.RECORDING
        daemon.render()
        await asyncio.sleep(0.2)
        self.assertIsNone(daemon.pause)
        daemon.limit.cancel()

    async def test_countdown_before_the_limit(self):
        limit = vh.HANDS_FREE_LIMIT
        self.addCleanup(setattr, vh, "HANDS_FREE_LIMIT", limit)
        vh.HANDS_FREE_LIMIT = 1.2
        daemon, ended = vh.Daemon(), []
        daemon.session = FakeSession(vh.State.READY)
        daemon.session.end = lambda: ended.append(True)
        daemon.command("toggle")
        daemon.session.state = vh.State.RECORDING
        daemon.render()
        await asyncio.sleep(0.5)
        self.assertEqual(daemon.desktop.message[0], "0:01 left")
        await asyncio.wait_for(daemon.limit, 2)
        self.assertEqual(ended, [True])

    async def test_refused_start_keeps_the_rephrase(self):
        daemon = vh.Daemon()
        daemon.desktop.tell = lambda message: asyncio.sleep(0)
        daemon.session = FakeSession(vh.State.RECORDING)
        daemon.command("rephrase")
        daemon.session.state = vh.State.TRANSCRIBING
        daemon.command("start")
        self.assertTrue(daemon.rephrase_next)


    async def test_live_words(self):
        """Words go to fcitx5 while recording, and are gone before the paste."""
        bin_dir = Path(tempfile.mkdtemp(dir=ROOT))
        log = bin_dir / "log"
        for name in ("busctl", "hyprctl", "wl-copy", "wl-paste", "omarchy-osd", "omarchy-shell", "notify-send"):
            (bin_dir / name).write_text(f'#!/bin/bash\necho "{name} ${{*: -1}}" >>{log}\n[[ {name} == hyprctl ]] && echo \'"address"\'\ntrue\n')
            (bin_dir / name).chmod(0o755)
        path = os.environ["PATH"]
        self.addCleanup(os.environ.update, PATH=path)
        os.environ["PATH"] = f"{bin_dir}:{path}"
        daemon = vh.Daemon()
        daemon.session = FakeSession(vh.State.READY)
        words = asyncio.create_task(daemon.desktop.show_words())
        for text in ("Can you", "इस code को", "-x " + "é" * 1000):
            daemon.heard(text)
            await asyncio.sleep(0.2)
        await daemon.finish("Can you check", False)
        daemon.settings.live = False
        daemon.heard("not shown")
        await asyncio.sleep(0.1)
        words.cancel()
        calls = log.read_text().splitlines()
        shown = [line.removeprefix("busctl ") for line in calls if line.startswith("busctl")]
        self.assertEqual((shown[0], len(shown), shown[1][:2], shown[2]), ("Can you", 3, "…é", ""))
        self.assertLess(len(shown[1].encode()), 2000)
        self.assertLess(calls.index("busctl "), calls.index("hyprctl o.universal_paste"))


class ClipboardTests(unittest.IsolatedAsyncioTestCase):
    async def deliver(self, types):
        """Pastes with stand-ins for the desktop's programs. Returns the clipboard after it."""
        bin_dir = Path(tempfile.mkdtemp(dir=ROOT))
        clip = bin_dir / "clip"
        clip.write_text("old")
        for name, body in {
            "hyprctl": """echo '{"address": "0x1"}'""",
            "wl-paste": f'case "$*" in *list-types*) {types} ;; *) cat {clip} ;; esac',
            "wl-copy": f'case "$*" in *--clear*) : >{clip} ;; *) cat >{clip} ;; esac',
        }.items():
            (bin_dir / name).write_text(f"#!/bin/bash\n{body}\n")
            (bin_dir / name).chmod(0o755)
        path = os.environ["PATH"]
        os.environ["PATH"] = f"{bin_dir}:{path}"
        try:
            self.assertTrue(await vh.Desktop().deliver("new"))
        finally:
            os.environ["PATH"] = path
        return clip.read_text()

    async def test_old_clipboard_comes_back(self):
        for types, after in [("echo text/plain", "old"), ("echo image/jpeg", "old"), ("exit 1", ""),
                             ("echo UNKNOWN", "new")]:
            with self.subTest(types=types):
                self.assertEqual(await self.deliver(types), after)


def tearDownModule():
    shutil.rmtree(ROOT)


if __name__ == "__main__":
    unittest.main()
