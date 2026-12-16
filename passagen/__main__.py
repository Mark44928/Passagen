"""CLI entry point for Passagen — a dependency-free password generator."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .clipboard import available_tool, set_clipboard
from .config import load_config, save_config
from .generator import (
    entropy_bits,
    generate,
    passphrase,
    passphrase_entropy,
    pronounceable,
    pronounceable_entropy,
    strength_label,
)

# Persisted option names and their built-in defaults (used when neither the
# command line nor the config file provides a value).
OPTION_DEFAULTS = {
    "length": 16,
    "words": 4,
    "count": 1,
    "no_upper": False,
    "no_lower": False,
    "no_digits": False,
    "no_symbols": False,
    "exclude_ambiguous": True,
    "exclude_similar": False,
    "min_digits": 0,
    "min_symbols": 0,
    "max_consecutive": 0,
    "separator": "",
    "group": 0,
    "capitalize": False,
    "append_number": False,
    "append_symbol": False,
}


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="passagen",
        description=(
            "A dependency-free password generator: strong passwords, "
            "passphrases and pronounceable passwords."
        ),
        epilog=(
            "examples:\n"
            "  passagen                                strong password (16 chars)\n"
            "  passagen generate --length 24 --copy    24 chars, copied to clipboard\n"
            "  passagen generate --passphrase --words 5 --capitalize\n"
            "  passagen generate --pronounceable --entropy\n"
            "  passagen generate --length 20 --save-defaults   remember settings\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"passagen {__version__}")
    p.add_argument("--tui", action="store_true", help="launch the interactive TUI")
    p.add_argument(
        "--theme",
        default="greenit",
        help="TUI theme (greenit/bluney/yellen/dracula/nord/mono)",
    )
    p.add_argument(
        "--config",
        metavar="PATH",
        default=None,
        help="config file for persisted defaults "
        "($PASSAGEN_CONFIG or ~/.config/passagen/config.json)",
    )
    p.add_argument(
        "--copy",
        action="store_true",
        help="copy the result to the system clipboard (opt-in; degrades "
        "gracefully when no clipboard tool is installed)",
    )
    sub = p.add_subparsers(dest="command")
    sub.add_parser("tui", help="launch the interactive TUI")

    gen = sub.add_parser(
        "generate", help="generate a password (extremely customizable)"
    )
    gen.add_argument("--length", type=int, default=None,
                     help="password length (default 16; for --pronounceable the "
                          "syllable portion, digit/symbol tails are appended)")
    gen.add_argument("--no-upper", action="store_true", default=None,
                     help="exclude uppercase letters")
    gen.add_argument("--no-lower", action="store_true", default=None,
                     help="exclude lowercase letters")
    gen.add_argument("--no-digits", action="store_true", default=None,
                     help="exclude digits")
    gen.add_argument("--no-symbols", action="store_true", default=None,
                     help="exclude symbols")
    gen.add_argument(
        "--exclude-ambiguous",
        dest="exclude_ambiguous",
        action="store_true",
        default=None,
        help="drop ambiguous characters Il1O0o (default)",
    )
    gen.add_argument(
        "--include-ambiguous",
        dest="exclude_ambiguous",
        action="store_false",
        default=None,
        help="keep ambiguous characters Il1O0o",
    )
    gen.add_argument("--exclude-similar", action="store_true", default=None,
                     help="also drop look-alike characters iIlL1oO0")
    gen.add_argument("--min-digits", type=int, default=None,
                     help="minimum number of digits (0 = no minimum)")
    gen.add_argument("--min-symbols", type=int, default=None,
                     help="minimum number of symbols (0 = no minimum)")
    gen.add_argument("--custom", default="", help="extra allowed characters")
    gen.add_argument("--forbid", default="", help="characters to forbid")
    gen.add_argument("--max-consecutive", type=int, default=None,
                     help="forbid runs of this many identical characters "
                          "(2 forbids adjacent repeats)")
    gen.add_argument("--separator", default=None, help="group separator")
    gen.add_argument("--group", type=int, default=None, help="group size")
    gen.add_argument("--count", type=int, default=None, help="number of passwords (default 1)")
    modes = gen.add_mutually_exclusive_group()
    modes.add_argument("--passphrase", action="store_true", help="diceware-style passphrase")
    modes.add_argument("--pronounceable", action="store_true", help="pronounceable password")
    gen.add_argument("--words", type=int, default=None, help="passphrase word count (default 4)")
    gen.add_argument("--capitalize", action="store_true", default=None,
                     help="capitalize each passphrase word")
    gen.add_argument("--append-number", action="store_true", default=None,
                     help="append a digit to a random passphrase word")
    gen.add_argument("--append-symbol", action="store_true", default=None,
                     help="append a symbol to the passphrase")
    gen.add_argument("--entropy", action="store_true", help="show entropy bits + strength label")
    gen.add_argument(
        "--save-defaults",
        action="store_true",
        help="save the resolved generation options as your defaults",
    )
    # SUPPRESS keeps the subparser from clobbering the top-level --copy/--config
    # values when they were given before the subcommand (e.g.
    # `passagen --copy generate`); the attribute is only written when the flag
    # is actually passed after `generate`.
    gen.add_argument(
        "--copy",
        action="store_true",
        default=argparse.SUPPRESS,
        help="copy the result to the system clipboard (opt-in)",
    )
    gen.add_argument(
        "--config",
        metavar="PATH",
        default=argparse.SUPPRESS,
        help="config file for persisted defaults",
    )
    return p


def _resolve(args: argparse.Namespace, cfg: dict) -> dict:
    """Merge built-in defaults <- config file <- command line."""
    opts = {}
    for name, default in OPTION_DEFAULTS.items():
        value = getattr(args, name, None)
        if value is None:
            value = cfg.get(name)
            if value is None:
                value = default
        opts[name] = value
    return opts


_BOOL_OPTS = (
    "no_upper", "no_lower", "no_digits", "no_symbols",
    "exclude_ambiguous", "exclude_similar",
    "capitalize", "append_number", "append_symbol",
)
_INT_OPTS = (
    "length", "words", "count", "min_digits", "min_symbols",
    "max_consecutive", "group",
)


def _check(opts: dict, fail) -> None:
    """Validate resolved options; *fail* reports the problem and exits."""
    # Config files are user-editable: a wrong-typed value must produce a
    # clean error, not a TypeError traceback (bool is a subclass of int,
    # so bools are checked first).
    for name in _BOOL_OPTS:
        if not isinstance(opts[name], bool):
            fail(f"config value for {name} must be true/false")
    for name in _INT_OPTS:
        if isinstance(opts[name], bool) or not isinstance(opts[name], int):
            fail(f"config value for {name} must be an integer")
    if not isinstance(opts["separator"], str):
        fail("config value for separator must be a string")
    length = opts["length"]
    if not 1 <= length <= 256:
        fail("--length must be between 1 and 256")
    if not 1 <= opts["words"] <= 20:
        fail("--words must be between 1 and 20")
    if not 1 <= opts["count"] <= 100:
        fail("--count must be between 1 and 100")
    if not 0 <= opts["min_digits"] <= length:
        fail("--min-digits must be between 0 and --length")
    if not 0 <= opts["min_symbols"] <= length:
        fail("--min-symbols must be between 0 and --length")
    if opts["min_digits"] + opts["min_symbols"] > length:
        fail("--min-digits + --min-symbols cannot exceed --length")
    if opts["max_consecutive"] < 0:
        fail("--max-consecutive must be >= 0")
    if opts["max_consecutive"] == 1:
        fail("--max-consecutive 1 is unsatisfiable (use 2 to forbid adjacent repeats)")
    if opts["group"] < 0:
        fail("--group must be >= 0")
    if opts["group"] > 0 and not opts["separator"]:
        fail("--group requires --separator")


def _report_clipboard(ok: bool) -> None:
    if ok:
        print("clipboard: copied to clipboard", file=sys.stderr)
    elif available_tool() is None:
        print(
            "clipboard: no clipboard tool available — install termux-api "
            "(Termux) or xclip/xsel/wl-clipboard to enable --copy",
            file=sys.stderr,
        )
    else:
        print(
            "clipboard: the clipboard tool failed — on Termux check that the "
            "Termux:API app is installed and authorized; on X11/Wayland check "
            "that a display session is running",
            file=sys.stderr,
        )


def _entropy_line(bits: float) -> str:
    return f"entropy: {bits:.1f} bits ({strength_label(bits)})"


def _print_all(results: list[str], copy: bool) -> None:
    for pw in results:
        print(pw)
    if copy and results:
        _report_clipboard(set_clipboard(results[-1]))


def _char_results(args: argparse.Namespace, opts: dict) -> list[str]:
    """Character-mode generation shared by bare and ``generate`` invocations."""
    results = generate(
        opts["length"],
        not opts["no_upper"],
        not opts["no_lower"],
        not opts["no_digits"],
        not opts["no_symbols"],
        opts["exclude_ambiguous"],
        opts["exclude_similar"],
        opts["min_digits"],
        opts["min_symbols"],
        getattr(args, "custom", ""),
        getattr(args, "forbid", ""),
        opts["max_consecutive"],
        opts["separator"],
        opts["group"],
        opts["count"],
    )
    return results if isinstance(results, list) else [results]


def _run_generate(args: argparse.Namespace, cfg: dict, fail) -> int:
    opts = _resolve(args, cfg)
    _check(opts, fail)

    if args.save_defaults:
        path = save_config(opts, args.config)
        print(f"saved defaults to {path}", file=sys.stderr)

    if args.passphrase:
        results = [
            passphrase(
                opts["words"],
                opts["separator"] or "-",
                opts["capitalize"],
                opts["append_number"],
                opts["append_symbol"],
            )
            for _ in range(opts["count"])
        ]
        _print_all(results, args.copy)
        if args.entropy:
            bits = passphrase_entropy(
                opts["words"],
                include_number=opts["append_number"],
                append_symbol=opts["append_symbol"],
            )
            print(_entropy_line(bits), file=sys.stderr)
        return 0

    if args.pronounceable:
        results = [
            pronounceable(
                opts["length"],
                not opts["no_upper"],
                not opts["no_digits"],
                not opts["no_symbols"],
            )
            for _ in range(opts["count"])
        ]
        _print_all(results, args.copy)
        if args.entropy:
            bits = pronounceable_entropy(
                opts["length"],
                not opts["no_digits"],
                not opts["no_symbols"],
            )
            print(_entropy_line(bits), file=sys.stderr)
        return 0

    try:
        results = _char_results(args, opts)
    except ValueError as exc:
        fail(str(exc))
    _print_all(results, args.copy)
    if args.entropy:
        bits = entropy_bits(
            opts["length"],
            not opts["no_upper"],
            not opts["no_lower"],
            not opts["no_digits"],
            not opts["no_symbols"],
            opts["exclude_ambiguous"],
            opts["exclude_similar"],
            getattr(args, "custom", ""),
            getattr(args, "forbid", ""),
        )
        print(_entropy_line(bits), file=sys.stderr)
    return 0


def _run_bare(args: argparse.Namespace, cfg: dict, fail) -> int:
    """Bare invocation (``passagen``): strong password from persisted defaults.

    Honours every persisted option (count, minimums, grouping,
    max-consecutive, ...), not just the character-set toggles.
    """
    opts = _resolve(args, cfg)
    _check(opts, fail)
    try:
        results = _char_results(args, opts)
    except ValueError as exc:
        fail(str(exc))
    _print_all(results, args.copy)
    bits = entropy_bits(
        opts["length"],
        not opts["no_upper"],
        not opts["no_lower"],
        not opts["no_digits"],
        not opts["no_symbols"],
        opts["exclude_ambiguous"],
        opts["exclude_similar"],
    )
    print(_entropy_line(bits), file=sys.stderr)
    return 0


def main(argv=None) -> int:
    p = _build_parser()
    args = p.parse_args(argv)

    if args.tui or args.command == "tui":
        try:
            from .tui import run
        except ImportError:
            p.error(
                "the TUI needs the 'textual' package: "
                "pip install 'passagen[tui]'"
            )
        run(args.theme)
        return 0

    cfg = load_config(args.config)
    if args.command is None:
        return _run_bare(args, cfg, p.error)
    return _run_generate(args, cfg, p.error)


if __name__ == "__main__":
    sys.exit(main())