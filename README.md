# Passagen

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-63C9A8.svg)](https://github.com/Mark44928/Passagen/releases)

**→ Live page: https://mark44928.github.io/Passagen/**

<img src="docs/screenshot.png" width="760" alt="Passagen screenshot">

A dependency-free **password generator** — strong random passwords and xkcd-style passphrases in one command. Python 3 standard library only.

```
python3 -m passagen                 # generate a strong password (default)
python3 -m passagen generate --length 24
python3 -m passagen generate --no-symbols
python3 -m passagen generate --passphrase --words 4
```

It also ships an **encrypted vault** (CLI + Textual TUI + exact HTML export) as a bonus — store and retrieve the passwords it generates.

**Encryption:** PBKDF2-HMAC-SHA256 (200k iterations) key derivation, SHA256-counter keystream, HMAC-SHA256 integrity (encrypt-then-MAC). Wrong master password is rejected.

## Vault (bonus)

```
python3 -m passagen init                 # create a vault (~/.config/passagen/vault.json)
python3 -m passagen add GitHub --username mark
python3 -m passagen list
python3 -m passagen get GitHub
python3 -m passagen tui                   # Textual TUI
python3 -m passagen export-html out.html  # exact HTML mirror of the vault
```

## Options

- `generate [--length N] [--no-digits] [--no-symbols]` — random password
- `generate --passphrase [--words N]` — xkcd-style passphrase
- `add <title> [--username U] [--url URL] [--notes N] [--password P]` — blank password = generate
- `--path <file>` — use a custom vault path

## TUI

`python3 -m passagen tui` — table of entries, live search, `g` generate (password/passphrase + copy), `a` add, `d` delete, `c` copy password, `e` export HTML, `q` quit.

## HTML export (exact)

`export-html` produces a static page that mirrors the vault **exactly** — every title, username, password, URL, and note, in order.

## Test

```
make check
```

## License

MIT.

---

<div align="center">
<img width="100%" src="https://api.star-history.com/svg?repos=Mark44928/Passagen&amp;type=Date" alt="Star history" />
</div>

---

**More projects:** [Mark44928's hub](https://mark44928.github.io/Mark44928/) — a family of dependency-free tools for Termux, Linux, and the terminal.