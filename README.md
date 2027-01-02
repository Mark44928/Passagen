# Passagen

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Password generator for strong passwords, xkcd-style passphrases, and pronounceable passwords. The core is Python stdlib only, and there is a JavaScript web port with the same options.

Works on Termux + Linux.

[![Release](https://img.shields.io/badge/Release-v1.2.1-63C9A8.svg)](https://github.com/Mark44928/Passagen/releases)

**→ Live page:** https://mark44928.github.io/Passagen/

## HTML edition

The live page is also a working in-browser generator. It has the same three
modes (strong / passphrase / pronounceable), the same options and the same
entropy labels, plus a theme picker (the default paper look and the six
TUI themes) and saved defaults. It is a port of the Python generator:

- `index.html`: app-first page (working generator on top, docs below)
- `js/passagen.js`: port of `passagen/generator.py` (zero DOM)
- `js/app.js`: UI wiring (tabs, clipboard, saved defaults, themes)
- `css/styles.css`: landing and app styles, theme custom properties

Zero dependencies and no network at runtime: classic scripts (no ES
modules), no CDN, no web fonts, so the page works fully offline, even
opened directly from `file://`. Passwords are generated locally with the
Web Crypto CSPRNG; nothing is sent anywhere and nothing is stored. Saved
defaults live in `localStorage` and hold generator options only, never
passwords (same rule as `--save-defaults`).

Parity with the Python edition is enforced by tests: `tests/test_html.py`
(static parity gate, part of `make check`) and `tests/test_html_js.mjs`
(node runtime parity: entropy tables computed from Python, pool parity,
exact error messages, RNG uniformity). See `AGENTS.md` for the invariants.

<img src="docs/screenshot.png" width="760" alt="Passagen screenshot">

<!-- screenshots -->

## Screenshots

![Passagen CLI](docs/screenshot-term.png)

## Quick start

```bash
python3 -m passagen                 # generate a strong password (default)
python3 -m passagen generate --length 24
python3 -m passagen generate --passphrase --words 4 --capitalize
python3 -m passagen generate --pronounceable
python3 -m passagen generate --entropy          # bits + strength label
python3 -m passagen generate --length 24 --copy # copy straight to clipboard
python3 -m passagen generate --length 20 --save-defaults  # remember these
```

<img src="docs/screenshot-cli.png" width="640" alt="Passagen CLI screenshot">

## Options

**Character mode**
- `--length N` (default 16, range 1–256)
- `--no-upper` / `--no-lower` / `--no-digits` / `--no-symbols`
- `--min-digits N` / `--min-symbols N`
- `--exclude-ambiguous` (default) / `--include-ambiguous`
- `--exclude-similar`
- `--custom "chars"` / `--forbid "chars"`
- `--max-consecutive N`: forbid runs of N or more identical characters
  (e.g. `2` forbids adjacent repeats; `1` is rejected as unsatisfiable)
- `--separator X --group N` (grouping requires a separator)
- `--count N` (1–100)

**Passphrase mode**
- `--passphrase --words N` (default 4, range 1–20)
- `--capitalize` / `--append-number` / `--append-symbol`
- `--separator X`

**Pronounceable mode**
- `--pronounceable` (mutually exclusive with `--passphrase`)

**Entropy**
- `--entropy`: prints bits and a strength label:
  `entropy: 105.7 bits (strong)`. Labels: very weak < 45, weak < 60,
  fair < 80, strong < 128, very strong ≥ 128 bits.

**Clipboard (opt-in)**
- `--copy`: copies the generated secret to the system clipboard.
  Uses `termux-clipboard-set` (Termux, via the `termux-api` package +
  Termux:API add-on), then falls back to `wl-copy`, `xclip`, `xsel` or
  `pbcopy`. If none is installed, generation still works and a hint is
  printed on stderr. The secret is piped through stdin only, never as a
  command-line argument, never written to disk, and never logged.
  On Termux the Termux:API *app* must be installed and authorized for the
  copy to actually happen; note that `termux-clipboard-set` can still exit
  successfully when the app is missing, so a "copied" message is not
  proof the clipboard received the text.

**Persisted defaults**
- `--save-defaults`: store the resolved generation options (never the
  generated secrets) in a config file: `$PASSAGEN_CONFIG`, `--config PATH`,
  or `~/.config/passagen/config.json` (0600 permissions). Saved options
  become the defaults for every invocation, including bare `passagen`;
  command-line flags always win.

## Validation

Out-of-range values fail fast with a clear message, e.g.
`passagen: error: --length must be between 1 and 256` (exit code 2).

## TUI

```bash
python3 -m passagen tui
python3 -m passagen --theme dracula tui
```

The Textual **secret forge** is a full dashboard rather than a form:

- Gradient `PASSAGEN` hero with live theme, active mode and session counter
- Color-coded secret card (digits, symbols, uppercase highlighted), reveal/hide,
  one-click copy, strength bar on a 0–128 bit scale with strength label, live
  entropy preview, and a session entropy sparkline that tracks **only bit counts**
  (never passwords)
- Three generator modes: strong password, passphrase and pronounceable
- Full character options (length, upper/lower/digits/symbols, exclude ambiguous
  and similar, extra/forbidden chars, minimum digits/symbols) and passphrase
  options (word count, separator, capitalize, append number/symbol)
- Presets for PIN, Wi-Fi, Vault and XKCD passphrases
- Keyboard-first: `G` generate · `C` copy · `R` reveal/hide · `T` cycle theme · `?` help · `Q` quit

Themes: `greenit`, `bluney`, `yellen`, `dracula`, `nord`, `mono`.
The TUI is the only part that needs a third-party package (the CLI itself
stays stdlib-only): `pip install 'passagen[tui]'`. Secrets are never logged,
stored or persisted; the entropy trace keeps numbers only.

## Related Mark44928 projects

- [Weatui](https://github.com/Mark44928/Weatui): terminal weather TUI
- [Solvamath](https://github.com/Mark44928/Solvamath): math puzzle game
- [SnakTUI](https://github.com/Mark44928/SnakTUI): neon Snake
- [Greenit](https://github.com/Mark44928/Greenit) · [Bluney](https://github.com/Mark44928/Bluney) · [Yellen](https://github.com/Mark44928/Yellen): theme families
- Full hub: [Mark44928](https://mark44928.github.io/Mark44928/)

## Test

```bash
make check
```

Runs unittest discovery (including the HTML parity gate `tests/test_html.py`),
`py_compile`, the screenshot assert, the TUI smoke test, `--version`, and the
HTML edition node parity suite (`node tests/test_html_js.mjs`).

## License

MIT.

---

<div align="center">
<img width="100%" src="https://api.star-history.com/svg?repos=Mark44928/Passagen&type=Date" alt="Star history" />
</div>
