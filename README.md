# Passagen

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-63C9A8.svg)](https://github.com/Mark44928/Passagen/releases)

**→ Live page: https://mark44928.github.io/Passagen/**

<img src="docs/screenshot.png" width="760" alt="Passagen screenshot">

A dependency-free **password generator** — strong random passwords, xkcd-style passphrases, and pronounceable passwords, all extremely customizable. Python 3 standard library only. Termux + Linux.

```
python3 -m passagen                 # generate a strong password (default)
python3 -m passagen generate --length 24
python3 -m passagen generate --passphrase --words 4 --capitalize
python3 -m passagen generate --pronounceable
python3 -m passagen generate --entropy
```

<img src="docs/screenshot-cli.png" width="640" alt="Passagen CLI screenshot">

## Options

**Character mode**
- `--length N` (default 16)
- `--no-upper` / `--no-lower` / `--no-digits` / `--no-symbols` — toggle character sets
- `--min-digits N` / `--min-symbols N` — guarantee minimums
- `--exclude-ambiguous` (default) / `--include-ambiguous` — drop `Il1O0o`
- `--exclude-similar` — drop look-alikes `iIlL1oO0`
- `--custom "chars"` — extra allowed characters
- `--forbid "chars"` — forbid specific characters
- `--max-consecutive N` — limit repeated characters
- `--separator X --group N` — group the output (e.g. `--separator - --group 4`)
- `--count N` — generate N at once

**Passphrase mode**
- `--passphrase --words N` (default 4)
- `--capitalize` — Title-case each word
- `--append-number` — add a digit to one word
- `--append-symbol` — trailing symbol
- `--separator X` — word separator (default `-`)

**Pronounceable mode**
- `--pronounceable` — consonant-vowel syllables (easy to read aloud)

**Entropy**
- `--entropy` — print the entropy in bits (also shown on the default run)

## TUI

```
python3 -m passagen tui      # or: python3 -m passagen --tui
```

An interactive Textual generator — length + toggles (upper/lower/digits/symbols/ambiguous), Generate / Passphrase / Pronounceable buttons, live entropy, and copy-to-clipboard. `q` quits.

**Themes:** `greenit`, `bluney`, `yellen`, `dracula`, `nord`, `mono` — set with `--theme` (e.g. `python3 -m passagen --theme dracula tui`) or switch live in the TUI's theme box. The form scrolls on narrow/short screens.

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