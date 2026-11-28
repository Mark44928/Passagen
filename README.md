# Passagen

A dependency-free password manager with **CLI**, **Textual TUI**, and an **exact HTML export**. Python 3 standard library only (Textual for the TUI).

**Encryption:** PBKDF2-HMAC-SHA256 (200k iterations) key derivation, SHA256-counter keystream, HMAC-SHA256 integrity (encrypt-then-MAC). Wrong master password is rejected.

## Install / run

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

`python3 -m passagen tui` — table of entries, live search, `a` add, `d` delete, `c` copy password, `e` export HTML, `q` quit.

## HTML export (exact)

`export-html` produces a static page that mirrors the vault **exactly** — every title, username, password, URL, and note, in order.

## Test

```
make check
```

## License

MIT.