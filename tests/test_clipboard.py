import os
import stat
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passagen import clipboard


def _stub_script(directory: str, name: str, body: str) -> str:
    """Create an executable stub tool inside *directory* and return its path."""
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(f"#!{sys.executable}\n" + body)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


class TestClipboard(unittest.TestCase):
    def test_no_tools_available(self):
        with mock.patch("shutil.which", return_value=None):
            self.assertIsNone(clipboard.available_tool())
            self.assertFalse(clipboard.set_clipboard("secret"))

    def test_empty_text_is_not_copied(self):
        with mock.patch("shutil.which", return_value="/bin/true"):
            self.assertFalse(clipboard.set_clipboard(""))

    def test_prefers_termux(self):
        def fake_which(name):
            return None if name != "termux-clipboard-set" else "/fake/termux-clipboard-set"

        with mock.patch("shutil.which", side_effect=fake_which):
            self.assertEqual(
                clipboard.available_tool(), ["/fake/termux-clipboard-set"]
            )

    def test_success_feeds_stdin_only(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "clip.txt")
            args_out = os.path.join(td, "args.txt")
            stub = _stub_script(
                td,
                "wl-copy",
                "import os, sys\n"
                f"open({out!r}, 'w').write(sys.stdin.read())\n"
                f"open({args_out!r}, 'w').write(' '.join(sys.argv[1:]))\n",
            )

            def fake_which(name):
                return stub if name == "wl-copy" else None

            with mock.patch("shutil.which", side_effect=fake_which):
                ok = clipboard.set_clipboard("hunter2-s3cret")
            self.assertTrue(ok)
            with open(out, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "hunter2-s3cret")
            # the secret must never appear as a command-line argument
            with open(args_out, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "")

    def test_failing_tool_degrades(self):
        with tempfile.TemporaryDirectory() as td:
            stub = _stub_script(td, "wl-copy", "import sys; sys.exit(1)\n")

            def fake_which(name):
                return stub if name == "wl-copy" else None

            with mock.patch("shutil.which", side_effect=fake_which):
                self.assertFalse(clipboard.set_clipboard("secret"))


if __name__ == "__main__":
    unittest.main()