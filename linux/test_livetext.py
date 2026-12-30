"""Checks the fcitx5 add-on in a private fcitx5: dbus-run-session python3 linux/test_livetext.py

It needs g++, fcitx5 and PyGObject. It does not touch the fcitx5 that is running."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from gi.repository import Gio, GLib

HERE = Path(__file__).resolve().parent
PREEDIT, PASSWORD = 1 << 1, 1 << 3


class LiveTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.TemporaryDirectory(prefix="voicehitch-livetext-")
        root = Path(cls.root.name)
        env = {key: value for key, value in os.environ.items() if key not in ("WAYLAND_DISPLAY", "DISPLAY")}
        env.update(XDG_DATA_HOME=f"{root}/data", XDG_CONFIG_HOME=f"{root}/config")
        subprocess.run([HERE / "livetext.sh", "build"], check=True, env=env)
        cls.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        cls.log = open(root / "log", "w")
        cls.fcitx = subprocess.Popen(["fcitx5", "--disable=all", "--enable=dbus,dbusfrontend,keyboard,voicehitch"],
                                     env=env, stdout=cls.log, stderr=cls.log)
        for _ in range(50):
            if cls.owned("org.fcitx.Fcitx5"):
                break
            cls.wait(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.fcitx.terminate()
        cls.fcitx.wait()
        cls.log.close()
        cls.root.cleanup()

    @classmethod
    def owned(cls, name):
        return cls.bus.call_sync("org.freedesktop.DBus", "/", "org.freedesktop.DBus", "NameHasOwner",
                                 GLib.Variant("(s)", (name,)), None, 0, 2000, None).unpack()[0]

    @staticmethod
    def wait(seconds):
        loop = GLib.MainLoop()
        GLib.timeout_add(int(seconds * 1000), loop.quit)
        loop.run()

    def call(self, path, interface, method, arguments=None):
        return self.bus.call_sync("org.fcitx.Fcitx5", path, interface, method, arguments, None, 0, 2000, None).unpack()

    def show(self, text):
        result, = self.call("/voicehitch", "io.github.malankar.VoiceHitch.LiveText", "Show", GLib.Variant("(s)", (text,)))
        self.wait(0.05)
        return result

    def text_box(self, flags=PREEDIT):
        """A text box with focus. Returns its path and a list that gets each preedit text."""
        path, _ = self.call("/org/freedesktop/portal/inputmethod", "org.fcitx.Fcitx.InputMethod1", "CreateInputContext",
                            GLib.Variant("(a(ss))", ([("program", "test")],)))
        seen = []
        self.bus.signal_subscribe(None, "org.fcitx.Fcitx.InputContext1", "UpdateFormattedPreedit", path, None, 0,
                                  lambda *event: seen.append("".join(part for part, _ in event[5].unpack()[0])))
        self.context(path, "SetCapability", GLib.Variant("(t)", (flags,)))
        self.context(path, "FocusIn")
        self.addCleanup(self.context, path, "DestroyIC")
        return path, seen

    def context(self, path, method, arguments=None):
        self.call(path, "org.fcitx.Fcitx.InputContext1", method, arguments)

    def test_words_appear_and_vanish(self):
        _, seen = self.text_box()
        for text in ("Can you", "Can you check", "नमस्ते", ""):
            self.assertTrue(self.show(text))
        self.assertEqual(seen, ["Can you", "Can you check", "नमस्ते", ""])

    def test_words_leave_a_box_that_lost_focus(self):
        first, seen_first = self.text_box()
        self.assertTrue(self.show("one"))
        _, seen_second = self.text_box()
        self.assertTrue(self.show("one two"))
        self.assertEqual((seen_first[-1], seen_second[-1]), ("", "one two"))
        self.show("")

    def test_places_that_get_no_words(self):
        path, seen = self.text_box()
        self.context(path, "FocusOut")
        self.assertFalse(self.show("no focus"))
        for flags in (0, PREEDIT | PASSWORD):
            seen = self.text_box(flags)[1]
            self.assertFalse(self.show("secret"))
            self.assertEqual(seen, [])
        seen = self.text_box()[1]
        self.assertFalse(self.show("x" * 2001))
        self.assertEqual(seen, [])


if __name__ == "__main__":
    unittest.main()
