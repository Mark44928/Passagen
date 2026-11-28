"""CLI entry point for Passagen — a dependency-free password generator."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .generator import entropy_bits, generate, passphrase, passphrase_entropy, pronounceable


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="passagen", description="A dependency-free password generator.")
    p.add_argument("--version", action="version", version=f"passagen {__version__}")
    p.add_argument("--tui", action="store_true", help="launch the interactive TUI")
    p.add_argument("--theme", default="greenit", help="TUI theme (greenit/bluney/yellen/dracula/nord/mono)")
    sub = p.add_subparsers(dest="command")
    sub.add_parser("tui", help="launch the interactive TUI")

    gen = sub.add_parser("generate", help="generate a password (extremely customizable)")
    gen.add_argument("--length", type=int, default=16)
    gen.add_argument("--no-upper", action="store_true")
    gen.add_argument("--no-lower", action="store_true")
    gen.add_argument("--no-digits", action="store_true")
    gen.add_argument("--no-symbols", action="store_true")
    gen.add_argument("--exclude-ambiguous", dest="exclude_ambiguous", action="store_true", default=True)
    gen.add_argument("--include-ambiguous", dest="exclude_ambiguous", action="store_false")
    gen.add_argument("--exclude-similar", action="store_true")
    gen.add_argument("--min-digits", type=int, default=0)
    gen.add_argument("--min-symbols", type=int, default=0)
    gen.add_argument("--custom", default="", help="extra allowed characters")
    gen.add_argument("--forbid", default="", help="characters to forbid")
    gen.add_argument("--max-consecutive", type=int, default=0)
    gen.add_argument("--separator", default="", help="group separator")
    gen.add_argument("--group", type=int, default=0, help="group size")
    gen.add_argument("--count", type=int, default=1)
    gen.add_argument("--passphrase", action="store_true")
    gen.add_argument("--words", type=int, default=4)
    gen.add_argument("--capitalize", action="store_true")
    gen.add_argument("--append-number", action="store_true")
    gen.add_argument("--append-symbol", action="store_true")
    gen.add_argument("--pronounceable", action="store_true")
    gen.add_argument("--entropy", action="store_true", help="show entropy bits")

    args = p.parse_args(argv)

    if args.tui or args.command == "tui":
        from .tui import run
        run(args.theme)
        return 0

    if args.command != "generate":
        pw = generate()
        print(pw)
        print(f"entropy: {entropy_bits():.1f} bits", file=sys.stderr)
        return 0

    if args.passphrase:
        print(passphrase(args.words, args.separator or "-", args.capitalize, args.append_number, args.append_symbol))
        if args.entropy:
            print(f"entropy: {passphrase_entropy(args.words):.1f} bits", file=sys.stderr)
        return 0
    if args.pronounceable:
        print(pronounceable(args.length, not args.no_upper, not args.no_digits, not args.no_symbols))
        return 0
    result = generate(
        args.length, not args.no_upper, not args.no_lower, not args.no_digits, not args.no_symbols,
        args.exclude_ambiguous, args.exclude_similar, args.min_digits, args.min_symbols,
        args.custom, args.forbid, args.max_consecutive, args.separator, args.group, args.count,
    )
    if args.count > 1:
        for pw in result:
            print(pw)
    else:
        print(result)
    if args.entropy:
        print(f"entropy: {entropy_bits(args.length, not args.no_upper, not args.no_lower, not args.no_digits, not args.no_symbols, args.exclude_ambiguous, args.exclude_similar, args.custom, args.forbid):.1f} bits", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())