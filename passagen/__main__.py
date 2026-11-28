"""CLI entry point for Passagen."""

from __future__ import annotations

import argparse
import getpass
import os
import sys

from . import __version__
from .generator import entropy_bits, generate, passphrase, passphrase_entropy, pronounceable
from .html_export import export_html
from .vault import Vault

DEFAULT_PATH = os.path.join(os.path.expanduser("~"), ".config", "passagen", "vault.json")


def _vault(args) -> Vault:
    v = Vault(args.path)
    if not v.exists():
        if args.command in ("init", "tui"):
            master = getpass.getpass("New master password: ")
            v.create(master)
            if args.command == "init":
                print(f"Vault created at {args.path}")
                sys.exit(0)
        else:
            print("No vault found. Run: passagen init", file=sys.stderr)
            sys.exit(1)
    master = getpass.getpass("Master password: ")
    try:
        v.unlock(master)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    return v


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="passagen", description="A dependency-free password generator (with an encrypted vault + TUI).")
    p.add_argument("--path", default=DEFAULT_PATH, help="vault file path")
    p.add_argument("--version", action="version", version=f"passagen {__version__}")
    p.add_argument("--tui", action="store_true", help="launch the Textual TUI (alias for `tui`)")
    sub = p.add_subparsers(dest="command")

    sub.add_parser("init", help="create a new vault")
    sub.add_parser("list", help="list entries")

    a = sub.add_parser("add", help="add an entry")
    a.add_argument("title")
    a.add_argument("--username", default="")
    a.add_argument("--url", default="")
    a.add_argument("--notes", default="")
    a.add_argument("--password", default="")

    g = sub.add_parser("get", help="show an entry")
    g.add_argument("title")

    d = sub.add_parser("delete", help="delete an entry")
    d.add_argument("title")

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

    ex = sub.add_parser("export-html", help="export the vault to an HTML page")
    ex.add_argument("output")

    sub.add_parser("tui", help="launch the Textual TUI")

    args = p.parse_args(argv)

    if args.tui and not args.command:
        args.command = "tui"

    if not args.command:
        pw = generate()
        print(pw)
        print(f"entropy: {entropy_bits():.1f} bits", file=sys.stderr)
        return 0

    if args.command == "generate":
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

    if args.command == "init":
        _vault(args)
        return 0

    v = _vault(args)

    if args.command == "list":
        for i, e in enumerate(v.entries):
            print(f"{i}. {e['title']}  ({e['username']})  {e.get('url','')}")
        return 0

    if args.command == "add":
        pw = args.password
        if not pw:
            try:
                pw = getpass.getpass("Password (blank = generate): ") or generate()
            except EOFError:
                pw = generate()
        v.add({"title": args.title, "username": args.username, "password": pw, "url": args.url, "notes": args.notes})
        print(f"Added {args.title}")
        return 0

    if args.command == "get":
        idx = v.find(args.title)
        if idx is None:
            print("not found", file=sys.stderr)
            return 1
        e = v.entries[idx]
        print(f"title:    {e['title']}\nusername: {e['username']}\npassword: {e['password']}\nurl:      {e.get('url','')}\nnotes:    {e.get('notes','')}")
        return 0

    if args.command == "delete":
        idx = v.find(args.title)
        if idx is None:
            print("not found", file=sys.stderr)
            return 1
        v.delete(idx)
        print(f"Deleted {args.title}")
        return 0

    if args.command == "export-html":
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(export_html(v.entries))
        print(f"Exported {len(v.entries)} entries to {args.output}")
        return 0

    if args.command == "tui":
        from .tui import run
        run(v)
        return 0

    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())