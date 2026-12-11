# Passagen

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Dependency-free password generator — strong passwords, xkcd-style passphrases, and pronounceable passwords. Extremely customizable. Python stdlib only.**

Works on Termux + Linux.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Release](https://img.shields.io/badge/Release-v1.0.0-63C9A8.svg)](https://github.com/Mark44928/Passagen/releases)

**→ Live page:** https://mark44928.github.io/Passagen/

<img src="docs/screenshot.png" width="760" alt="Passagen screenshot">

<!-- screenshots -->

## Screenshots

![Passagen site (live)](docs/screenshot-web.png)

![Passagen CLI](docs/screenshot-term.png)

## Quick start

```bash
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
- `--no-upper` / `--no-lower` / `--no-digits` / `--no-symbols`
- `--min-digits N` / `--min-symbols N`
- `--exclude-ambiguous` (default) / `--include-ambiguous`
- `--exclude-similar`
- `--custom "chars"` / `--forbid "chars"`
- `--max-consecutive N`
- `--separator X --group N`
- `--count N`

**Passphrase mode**
- `--passphrase --words N` (default 4)
- `--capitalize` / `--append-number` / `--append-symbol`
- `--separator X`

**Pronounceable mode**
- `--pronounceable`

**Entropy**
- `--entropy`

## TUI

```bash
python3 -m passagen tui
```

Interactive Textual generator with live entropy and copy-to-clipboard. Themes: `greenit`, `bluney`, `yellen`, `dracula`, `nord`, `mono`.

## Related Mark44928 projects

- [Weatui](https://github.com/Mark44928/Weatui) — terminal weather TUI
- [Solvamath](https://github.com/Mark44928/Solvamath) — math puzzle game
- [SnakTUI](https://github.com/Mark44928/SnakTUI) — neon Snake
- [Greenit](https://github.com/Mark44928/Greenit) · [Bluney](https://github.com/Mark44928/Bluney) · [Yellen](https://github.com/Mark44928/Yellen) — theme families
- Full hub: [Mark44928](https://mark44928.github.io/Mark44928/)

## Test

```bash
make check
```

## License

MIT.

---

<div align="center">
<img width="100%" src="https://api.star-history.com/svg?repos=Mark44928/Passagen&type=Date" alt="Star history" />
</div>
