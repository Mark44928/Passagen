import io
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passagen.__main__ import main
from passagen.config import config_path, load_config, save_config


def run_cli(argv):
    """Run the CLI, returning (stdout, stderr). SystemExit is propagated."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestConfig(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            settings = {"length": 24, "exclude_ambiguous": True, "separator": "-"}
            save_config(settings, path)
            self.assertEqual(load_config(path), settings)

    def test_permissions(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            save_config({"length": 12}, path)
            mode = stat.S_IMODE(os.stat(path).st_mode)
            self.assertEqual(mode, 0o600)

    def test_non_scalar_values_dropped(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            save_config({"length": 8, "bad": {"nested": 1}}, path)
            self.assertEqual(load_config(path), {"length": 8})

    def test_missing_and_corrupt(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            self.assertEqual(load_config(path), {})
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("not json {")
            self.assertEqual(load_config(path), {})

    def test_env_var(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "custom.json")
            with mock.patch.dict(os.environ, {"PASSAGEN_CONFIG": path}):
                save_config({"words": 5})
                self.assertEqual(load_config(), {"words": 5})

    def test_xdg_config_home(self):
        with tempfile.TemporaryDirectory() as td:
            env = {"XDG_CONFIG_HOME": td}
            env.pop("PASSAGEN_CONFIG", None)
            with mock.patch.dict(os.environ, env, clear=False):
                os.environ.pop("PASSAGEN_CONFIG", None)
                self.assertEqual(
                    config_path(), os.path.join(td, "passagen", "config.json")
                )


class TestCli(unittest.TestCase):
    def setUp(self):
        self._saved = os.environ.pop("PASSAGEN_CONFIG", None)

    def tearDown(self):
        if self._saved is not None:
            os.environ["PASSAGEN_CONFIG"] = self._saved

    def test_bare(self):
        code, out, err = run_cli([])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip()), 16)
        self.assertIn("entropy:", err)
        self.assertIn("bits (", err)

    def test_length_flag(self):
        _, out, _ = run_cli(["generate", "--length", "24"])
        self.assertEqual(len(out.strip()), 24)

    def test_count(self):
        _, out, _ = run_cli(["generate", "--count", "3", "--length", "8"])
        self.assertEqual(len(out.strip().splitlines()), 3)

    def test_invalid_length(self):
        with self.assertRaises(SystemExit) as ctx:
            run_cli(["generate", "--length", "0"])
        self.assertEqual(ctx.exception.code, 2)

    def test_group_requires_separator(self):
        with self.assertRaises(SystemExit):
            run_cli(["generate", "--group", "4"])

    def test_modes_mutually_exclusive(self):
        with self.assertRaises(SystemExit):
            run_cli(["generate", "--passphrase", "--pronounceable"])

    def test_min_digits_over_length(self):
        with self.assertRaises(SystemExit):
            run_cli(["generate", "--length", "8", "--min-digits", "9"])

    def test_entropy_label(self):
        _, _, err = run_cli(["generate", "--length", "32", "--entropy"])
        self.assertIn("bits (", err)

    def test_save_defaults_then_bare_uses_them(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            code, _, err = run_cli(
                ["generate", "--length", "21", "--config", path, "--save-defaults"]
            )
            self.assertEqual(code, 0)
            self.assertIn("saved defaults", err)
            _, out, _ = run_cli(["--config", path])
            self.assertEqual(len(out.strip()), 21)

    def test_cli_flag_overrides_config(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            save_config({"length": 30}, path)
            _, out, _ = run_cli(["generate", "--length", "10", "--config", path])
            self.assertEqual(len(out.strip()), 10)

    def test_copy_without_tool_degrades(self):
        with mock.patch("passagen.__main__.set_clipboard", return_value=False):
            _, out, err = run_cli(["generate", "--length", "8", "--copy"])
        self.assertEqual(len(out.strip()), 8)
        self.assertIn("clipboard:", err)
        self.assertNotIn(out.strip(), err)  # secret never echoed on stderr

    def test_copy_success_message(self):
        with mock.patch("passagen.__main__.set_clipboard", return_value=True) as m:
            _, out, err = run_cli(["generate", "--length", "8", "--copy"])
        m.assert_called_once_with(out.strip())
        self.assertIn("copied to clipboard", err)


    def test_unsatisfiable_min_digits_exits_2(self):
        with self.assertRaises(SystemExit) as ctx:
            run_cli(["generate", "--length", "8", "--no-digits", "--min-digits", "1"])
        self.assertEqual(ctx.exception.code, 2)

    def test_max_consecutive_one_exits_2(self):
        with self.assertRaises(SystemExit) as ctx:
            run_cli(["generate", "--max-consecutive", "1"])
        self.assertEqual(ctx.exception.code, 2)

    def test_bad_config_type_fails_clean(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write('{"length": "twenty"}')
            with self.assertRaises(SystemExit) as ctx:
                run_cli(["--config", path])
            self.assertEqual(ctx.exception.code, 2)

    def test_bare_honours_persisted_options(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            save_config(
                {"length": 12, "count": 2, "separator": "-", "group": 4, "min_digits": 2},
                path,
            )
            code, out, err = run_cli(["--config", path])
            self.assertEqual(code, 0)
            lines = out.strip().splitlines()
            self.assertEqual(len(lines), 2)
            for line in lines:
                # "-" is in the password alphabet too, so check the full line
                # length: 12 chars in groups of 4 => two group separators.
                self.assertEqual(len(line), 12 + 2)
                self.assertGreaterEqual(sum(c.isdigit() for c in line), 2)
            self.assertIn("entropy:", err)

    def test_pronounceable_entropy_flag(self):
        _, out, err = run_cli(["generate", "--pronounceable", "--entropy"])
        self.assertGreater(len(out.strip()), 0)
        self.assertIn("entropy:", err)

    def test_top_level_copy_applies_to_subcommand(self):
        # regression: `--copy generate` used to be silently dropped because
        # the subparser default overwrote the top-level value
        with mock.patch("passagen.__main__.set_clipboard", return_value=True) as m:
            _, out, err = run_cli(["--copy", "generate", "--length", "8"])
        m.assert_called_once_with(out.strip())
        self.assertIn("clipboard:", err)

    def test_top_level_config_applies_to_subcommand(self):
        # regression: `--config X generate` used to be silently dropped
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            save_config({"length": 12}, path)
            _, out, _ = run_cli(["--config", path, "generate"])
            self.assertEqual(len(out.strip()), 12)

    def test_subcommand_config_wins_over_top_level(self):
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "a.json")
            b = os.path.join(td, "b.json")
            save_config({"length": 11}, a)
            save_config({"length": 13}, b)
            _, out, _ = run_cli(["--config", a, "generate", "--config", b])
            self.assertEqual(len(out.strip()), 13)

    def test_tui_without_textual_fails_clean(self):
        with mock.patch.dict(sys.modules, {"passagen.tui": None}), \
            self.assertRaises(SystemExit) as ctx:
            run_cli(["--tui"])
        self.assertEqual(ctx.exception.code, 2)

    def test_clipboard_missing_tool_message(self):
        with mock.patch("passagen.__main__.set_clipboard", return_value=False), \
             mock.patch("passagen.__main__.available_tool", return_value=None):
            _, _, err = run_cli(["generate", "--length", "8", "--copy"])
        self.assertIn("no clipboard tool available", err)

    def test_clipboard_tool_failure_message(self):
        # regression: a present-but-failing tool used to be reported as
        # "no clipboard tool available"
        with mock.patch("passagen.__main__.set_clipboard", return_value=False), \
             mock.patch("passagen.__main__.available_tool", return_value=["/usr/bin/xclip"]):
            _, _, err = run_cli(["generate", "--length", "8", "--copy"])
        self.assertIn("failed", err)
        self.assertNotIn("no clipboard tool available", err)

    def test_save_defaults_never_stores_secrets(self):
        # security invariant: generated secrets must never reach the config file
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            with mock.patch("passagen.__main__.set_clipboard", return_value=True):
                _, out, _ = run_cli(
                    ["generate", "--length", "20", "--config", path,
                     "--copy", "--save-defaults"]
                )
            secret = out.strip()
            self.assertEqual(len(secret), 20)
            with open(path, encoding="utf-8") as fh:
                stored = fh.read()
            self.assertNotIn(secret, stored)

    def test_words_range_validated(self):
        for bad in ("0", "21"):
            with self.assertRaises(SystemExit):
                run_cli(["generate", "--passphrase", "--words", bad])

    def test_count_range_validated(self):
        for bad in ("0", "101"):
            with self.assertRaises(SystemExit):
                run_cli(["generate", "--count", bad])

    def test_length_bounds_validated(self):
        with self.assertRaises(SystemExit):
            run_cli(["generate", "--length", "257"])
        _, out, _ = run_cli(["generate", "--length", "256"])
        self.assertEqual(len(out.strip()), 256)

    def test_min_symbols_over_length(self):
        with self.assertRaises(SystemExit):
            run_cli(["generate", "--length", "8", "--min-symbols", "9"])

    def test_passphrase_entropy_reflects_append_number(self):
        _, _, err_plain = run_cli(["generate", "--passphrase", "--entropy"])
        _, _, err_num = run_cli(
            ["generate", "--passphrase", "--entropy", "--append-number"]
        )
        self.assertNotEqual(err_plain, err_num)


if __name__ == "__main__":
    unittest.main()