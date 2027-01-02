"""Textual TUI for Passagen — a vivid, themeable secret forge."""

from __future__ import annotations

from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.css.stylesheet import Stylesheet
from textual.widgets import (
    Button,
    Checkbox,
    Footer,
    Header,
    Input,
    Sparkline,
    Static,
)

from .clipboard import set_clipboard
from .generator import (
    entropy_bits,
    generate,
    passphrase,
    passphrase_entropy,
    pronounceable,
    pronounceable_entropy,
    strength_label,
)

THEMES = {
    "greenit": {
        "bg": "#0C1F17", "panel": "#122A1F", "panel2": "#1B3A2B",
        "fg": "#DEF4E5", "muted": "#78997F", "accent": "#7BD88F",
        "accent2": "#F6C177", "danger": "#F07178",
    },
    "bluney": {
        "bg": "#0E1B2E", "panel": "#122A46", "panel2": "#1B3658",
        "fg": "#E3EFF9", "muted": "#7897B3", "accent": "#7DBBFF",
        "accent2": "#F5C2E7", "danger": "#F07178",
    },
    "yellen": {
        "bg": "#171408", "panel": "#24200C", "panel2": "#332B10",
        "fg": "#F3E8B8", "muted": "#A79765", "accent": "#F2D14E",
        "accent2": "#FF9E64", "danger": "#C76A52",
    },
    "dracula": {
        "bg": "#282A36", "panel": "#343746", "panel2": "#44475A",
        "fg": "#F8F8F2", "muted": "#6272A4", "accent": "#BD93F9",
        "accent2": "#FF79C6", "danger": "#FF5555",
    },
    "nord": {
        "bg": "#2E3440", "panel": "#3B4252", "panel2": "#434C5E",
        "fg": "#ECEFF4", "muted": "#8A9BB0", "accent": "#88C0D0",
        "accent2": "#A3BE8C", "danger": "#BF616A",
    },
    "mono": {
        "bg": "#121212", "panel": "#1A1A1A", "panel2": "#242424",
        "fg": "#E0E0E0", "muted": "#888888", "accent": "#F0F0F0",
        "accent2": "#BBBBBB", "danger": "#FF6B6B",
    },
}

BASE_CSS = """
#panel { height: 1fr; padding: 1 2; }
#hero { height: auto; padding: 1 2; margin-bottom: 1; text-align: center; }
.section-label { height: 1; margin: 1 0 0 1; text-style: bold; }
#result-card { height: auto; padding: 1 2; margin-bottom: 1; }
#result { height: auto; min-height: 3; padding: 1 2; margin: 1 0; text-align: center; }
#meter { height: 1; text-align: center; }
#stats { height: auto; text-align: center; margin: 0 0 1 0; }
.action-row { height: 3; }
.action-row Button { width: 1fr; margin: 0 1 0 0; }
#modes { height: 3; margin: 0 0 1 0; }
#modes Button { width: 1fr; margin: 0 1 0 0; }
Button { height: 3; content-align: center middle; }
#options-card, #phrase-card { height: auto; padding: 1 2; }
Input { height: 3; margin: 0 0 1 0; }
.input-row { height: 3; }
.input-row Input { width: 1fr; margin: 0 1 0 0; }
Checkbox { height: 1; width: auto; border: none; padding: 0 1 0 0; margin: 0 0 0 1; background: transparent; }
#spark { height: 3; margin: 0 1; width: 100%; }
#session { height: 1; text-align: center; margin: 0 0 1 0; }
.preset-row { height: 3; }
.preset-row Button { width: 1fr; margin: 0 1 0 0; }
#help { height: auto; padding: 1 2; margin: 1 0; }
#status { height: 1; margin: 0 1; }
"""


def theme_css(name: str) -> str:
    p = THEMES.get(name, THEMES["greenit"])
    return f"""
Screen {{ background: {p['bg']}; color: {p['fg']}; }}
Header {{ background: {p['panel']}; color: {p['accent2']}; }}
Footer {{ background: {p['panel']}; color: {p['muted']}; }}
#panel {{ background: {p['bg']}; }}
#hero {{ background: {p['panel']}; border: double {p['accent']}; color: {p['fg']}; }}
#result-card {{ background: {p['panel']}; border: round {p['accent2']}; }}
.section-label {{ color: {p['accent']}; }}
#result {{ background: {p['bg']}; color: {p['fg']}; border: round {p['accent']}; }}
#meter {{ color: {p['accent']}; }}
#stats {{ color: {p['muted']}; }}
Button {{ background: {p['panel2']}; color: {p['fg']}; border: round {p['muted']}; }}
Button:hover {{ background: {p['accent']}; color: {p['bg']}; border: round {p['accent2']}; }}
Button:focus {{ background: {p['accent']}; color: {p['bg']}; border: round {p['accent2']}; }}
.mode-active {{ background: {p['accent']}; color: {p['bg']}; border: round {p['accent2']}; text-style: bold; }}
#options-card, #phrase-card {{ background: {p['panel']}; border: round {p['muted']}; }}
Input {{ background: {p['bg']}; color: {p['fg']}; border: round {p['muted']}; }}
Input:focus {{ border: round {p['accent2']}; }}
Checkbox {{ color: {p['fg']}; background: transparent; border: none; }}
Checkbox:focus {{ color: {p['accent2']}; background: transparent; border: none; }}
Checkbox > .toggle--button {{ color: {p['muted']}; background: transparent; }}
Checkbox.-on > .toggle--button {{ color: {p['accent']}; background: transparent; }}
#spark > .sparkline--max-color {{ color: {p['accent2']}; }}
#spark > .sparkline--min-color {{ color: {p['accent']}; }}
#session {{ color: {p['muted']}; }}
#help {{ background: {p['panel']}; border: round {p['accent']}; color: {p['fg']}; }}
#status {{ color: {p['muted']}; }}
.status-ok {{ color: {p['accent']}; }}
.status-err {{ color: {p['danger']}; }}
"""


def _hex_rgb(value: str) -> tuple[int, int, int]:
    h = value.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _mix(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = _hex_rgb(c1)
    r2, g2, b2 = _hex_rgb(c2)
    t = max(0.0, min(1.0, t))
    return f"#{round(r1 + (r2 - r1) * t):02x}{round(g1 + (g2 - g1) * t):02x}{round(b1 + (b2 - b1) * t):02x}"


def _gradient(text: str, colors: list[str]) -> Text:
    out = Text(justify="center")
    n = max(1, len(text) - 1)
    for i, ch in enumerate(text):
        if ch == " ":
            out.append(" ")
            continue
        pos = i / n * (len(colors) - 1)
        idx = min(int(pos), len(colors) - 2)
        out.append(ch, style="bold " + _mix(colors[idx], colors[idx + 1], pos - idx))
    return out


class PassagenApp(App):
    TITLE = "PASSAGEN"
    SUB_TITLE = "secret forge"
    BINDINGS = [
        ("g", "quick_generate", "Generate"),
        ("c", "copy_secret", "Copy"),
        ("r", "toggle_reveal", "Reveal"),
        ("t", "cycle_theme", "Theme"),
        ("question_mark", "toggle_help", "Help"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self, theme: str = "greenit") -> None:
        super().__init__()
        self._value = ""
        self._theme = theme if theme in THEMES else "greenit"
        self._mode = "character"
        self._revealed = True
        self._error = ""
        self._last_bits: float | None = None
        self._entropy_history: list[float] = []
        self._generated_count = 0
        self._help_visible = False
        self.CSS = BASE_CSS + theme_css(self._theme)

    def _p(self) -> dict:
        return THEMES.get(self._theme, THEMES["greenit"])

    def _mode_label(self) -> str:
        return {"character": "strong password", "passphrase": "passphrase", "pronounceable": "pronounceable"}[self._mode]

    def _hero_text(self) -> Text:
        p = self._p()
        out = _gradient("P A S S A G E N", [p["accent"], p["fg"], p["accent2"]])
        out.justify = "center"
        out.append("\n")
        word = "key" if self._generated_count == 1 else "keys"
        out.append(f"◆ {self._theme}  ·  {self._mode_label()}  ·  {self._generated_count} {word} forged", style=p["muted"])
        return out

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with VerticalScroll(id="panel"):
            yield Static(self._hero_text(), id="hero")
            with Vertical(id="result-card"):
                yield Static("◆ GENERATED SECRET", classes="section-label")
                yield Static("", id="result")
                yield Static("", id="meter")
                yield Static("", id="stats")
                with Horizontal(classes="action-row"):
                    yield Button("Copy", id="copy", variant="primary")
                    yield Button("Hide", id="reveal")
                    yield Button("Help", id="help-btn")
            yield Static("◆ GENERATORS", classes="section-label")
            with Horizontal(id="modes"):
                yield Button("⚡ Strong", id="gen", variant="primary")
                yield Button("📖 Passphrase", id="phrase")
                yield Button("✨ Pronounceable", id="pron")
            yield Static("◆ ENTROPY TRACE", classes="section-label")
            yield Sparkline([], summary_function=max, id="spark")
            yield Static("", id="session")
            yield Static("◆ CHARACTER OPTIONS", classes="section-label")
            with Vertical(id="options-card"):
                yield Input(placeholder="length (1–256, default 16)", id="length")
                yield Checkbox("Uppercase", value=True, id="upper")
                yield Checkbox("Lowercase", value=True, id="lower")
                yield Checkbox("Digits", value=True, id="digits")
                yield Checkbox("Symbols", value=True, id="symbols")
                yield Checkbox("Exclude ambiguous (Il1O0o)", value=True, id="ambig")
                yield Checkbox("Exclude similar (iIlL1oO0)", value=False, id="similar")
                with Horizontal(classes="input-row"):
                    yield Input(placeholder="extra chars", id="custom")
                    yield Input(placeholder="forbid chars", id="forbid")
                with Horizontal(classes="input-row"):
                    yield Input(placeholder="min digits (0)", id="mindigits")
                    yield Input(placeholder="min symbols (0)", id="minsymbols")
            yield Static("◆ PASSPHRASE OPTIONS", classes="section-label")
            with Vertical(id="phrase-card"):
                with Horizontal(classes="input-row"):
                    yield Input(placeholder="words (default 4)", id="words")
                    yield Input(value="-", placeholder="separator", id="sep")
                yield Checkbox("Capitalize words", value=False, id="cap")
                yield Checkbox("Append number", value=False, id="num")
                yield Checkbox("Append symbol", value=False, id="sym")
            yield Static("◆ PRESETS", classes="section-label")
            with Horizontal(classes="preset-row"):
                yield Button("PIN (8 digits)", id="preset-pin")
                yield Button("Wi-Fi (20 chars)", id="preset-wifi")
            with Horizontal(classes="preset-row"):
                yield Button("Vault (32 chars)", id="preset-vault")
                yield Button("XKCD (5 words)", id="preset-xkcd")
            yield Static("", id="help")
            yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#help", Static).display = False
        self._set_mode("character")
        self._update_result()
        self._refresh_preview()
        self._update_session()
        self._set_status("ready — press G or choose a generator", "")
        self.call_after_refresh(self.query_one("#panel", VerticalScroll).focus)

    def _refresh_dynamic(self) -> None:
        self.query_one("#hero", Static).update(self._hero_text())
        self._update_result()
        self._refresh_preview()
        self._update_session()

    def action_cycle_theme(self) -> None:
        names = list(THEMES)
        self._theme = names[(names.index(self._theme) + 1) % len(names)]
        sheet = Stylesheet()
        sheet.add_source(BASE_CSS + theme_css(self._theme))
        self.stylesheet = sheet
        self.refresh_css()
        self._refresh_dynamic()
        self._set_status(f"theme: {self._theme}", "ok")

    def action_quick_generate(self) -> None:
        self._set_mode("character")
        self._generate()

    def action_copy_secret(self) -> None:
        self._copy_secret()

    def action_toggle_reveal(self) -> None:
        self._toggle_reveal()

    def action_toggle_help(self) -> None:
        self._help_visible = not self._help_visible
        help_widget = self.query_one("#help", Static)
        help_widget.display = self._help_visible
        if self._help_visible:
            help_widget.update(
                "G generate · C copy · R show/hide · T cycle theme · ? close help\n"
                "Tab / Shift+Tab move focus · Enter activates a button · presets are below the options.\n"
                "Everything runs locally; secrets are never logged, stored, or persisted.\n"
                "The entropy trace keeps only bit counts, never passwords. Strength: 0–127 bits,\n"
                "128+ bits = very strong. Copy uses your OS clipboard tool (termux-api / xclip / wl-clipboard)."
            )
            self._set_status("help opened — press ? or Esc-style toggle again to close", "")
        else:
            self._set_status("help closed", "")

    def _set_mode(self, mode: str) -> None:
        self._mode = mode if mode in ("character", "passphrase", "pronounceable") else "character"
        for bid, name in (("gen", "character"), ("phrase", "passphrase"), ("pron", "pronounceable")):
            try:
                btn = self.query_one("#" + bid, Button)
            except Exception:
                continue
            if name == self._mode:
                btn.add_class("mode-active")
            else:
                btn.remove_class("mode-active")
        try:
            self.query_one("#hero", Static).update(self._hero_text())
        except Exception:
            pass

    def _check(self, wid: str) -> bool:
        return bool(self.query_one("#" + wid, Checkbox).value)

    def _length(self) -> int:
        raw = self.query_one("#length", Input).value.strip()
        # isdigit() also accepts unicode digits (e.g. "²") that int() rejects,
        # and 0 / out-of-range values must not reach generate().
        try:
            value = int(raw)
        except ValueError:
            return 16
        return value if 1 <= value <= 256 else 16

    def _bounded_int(self, wid: str, default: int, lo: int, hi: int) -> int:
        raw = self.query_one("#" + wid, Input).value.strip()
        try:
            value = int(raw)
        except ValueError:
            return default
        return value if lo <= value <= hi else default

    def _words(self) -> int:
        return self._bounded_int("words", 4, 1, 20)

    def _separator(self) -> str:
        return self.query_one("#sep", Input).value or "-"

    def _char_args(self) -> tuple:
        length = self._length()
        min_digits = self._bounded_int("mindigits", 0, 0, length)
        min_symbols = self._bounded_int("minsymbols", 0, 0, length)
        return (
            length,
            self._check("upper"),
            self._check("lower"),
            self._check("digits"),
            self._check("symbols"),
            self._check("ambig"),
            self._check("similar"),
            min_digits,
            min_symbols,
            self.query_one("#custom", Input).value,
            self.query_one("#forbid", Input).value,
        )

    def _generate(self) -> None:
        try:
            args = self._char_args()
            pw = generate(*args)
            bits = entropy_bits(*args[:7], args[9], args[10])
        except ValueError as exc:
            # e.g. every character set unchecked: show the reason instead of
            # crashing, and drop any stale secret from the copy buffer.
            self._show_error(str(exc))
            return
        self._show(pw, bits, "character")

    def _passphrase(self, mode: str = "passphrase") -> None:
        words = self._words()
        cap, num, sym = self._check("cap"), self._check("num"), self._check("sym")
        value = passphrase(words, self._separator(), cap, num, sym)
        bits = passphrase_entropy(words, include_number=num, append_symbol=sym)
        self._show(value, bits, mode)

    def _pronounceable(self) -> None:
        length = self._length()
        digits, symbols = self._check("digits"), self._check("symbols")
        value = pronounceable(length, self._check("upper"), digits, symbols)
        bits = pronounceable_entropy(length, digits, symbols)
        self._show(value, bits, "pronounceable")

    def _preview_bits(self) -> float | None:
        try:
            if self._mode == "passphrase":
                return passphrase_entropy(
                    self._words(),
                    include_number=self._check("num"),
                    append_symbol=self._check("sym"),
                )
            if self._mode == "pronounceable":
                return pronounceable_entropy(self._length(), self._check("digits"), self._check("symbols"))
            args = self._char_args()
            return entropy_bits(*args[:7], args[9], args[10])
        except (ValueError, Exception):
            return None

    def _show(self, value: str, bits: float, mode: str) -> None:
        # _value holds the raw secret only (never display suffix or markup), so
        # Copy cannot accidentally include the entropy annotation.
        self._value = value
        self._last_bits = float(bits)
        self._error = ""
        self._revealed = True
        self._entropy_history.append(round(float(bits), 2))
        self._entropy_history = self._entropy_history[-24:]
        self._generated_count += 1
        self._set_mode(mode)
        self._update_result()
        self._refresh_preview()
        self._update_session()
        self._set_status(f"fresh {self._mode_label()} forged", "ok")

    def _show_error(self, message: str) -> None:
        self._value = ""
        self._last_bits = None
        self._error = message
        self._update_result()
        self._refresh_preview()
        self._set_status(message, "err")

    def _update_result(self) -> None:
        host = self.query_one("#result", Static)
        p = self._p()
        out = Text(justify="center")
        if self._error:
            out.append(self._error, style="bold " + p["danger"])
        elif not self._value:
            out.append("✦ your next secret lands here ✦", style=p["muted"])
            out.append("\nPress G or pick a generator below", style=p["muted"])
        else:
            if self._revealed:
                for ch in self._value:
                    if ch.isdigit():
                        out.append(ch, style="bold " + p["accent2"])
                    elif ch.isupper():
                        out.append(ch, style="bold " + p["fg"])
                    elif ch.isalpha():
                        out.append(ch, style=p["fg"])
                    else:
                        out.append(ch, style="bold " + p["accent"])
            else:
                out.append("•" * min(len(self._value), 64) + ("…" if len(self._value) > 64 else ""), style="bold " + p["muted"])
            if self._last_bits is not None:
                out.append(f"  ({self._last_bits:.0f} bits)  ·  {strength_label(self._last_bits)}", style=p["muted"])
        host.update(out)

    def _update_session(self) -> None:
        p = self._p()
        try:
            self.query_one("#spark", Sparkline).data = list(self._entropy_history)
        except Exception:
            pass
        out = Text(justify="center")
        if not self._generated_count:
            out.append("SESSION  ·  no keys yet  ·  only entropy counts are tracked", style=p["muted"])
        else:
            peak = max(self._entropy_history)
            avg = sum(self._entropy_history) / len(self._entropy_history)
            word = "key" if self._generated_count == 1 else "keys"
            out.append("SESSION  ·  ", style=p["muted"])
            out.append(f"{self._generated_count} {word}", style="bold " + p["fg"])
            out.append("  ·  peak ", style=p["muted"])
            out.append(f"{peak:.0f} bits", style="bold " + p["accent2"])
            out.append("  ·  avg ", style=p["muted"])
            out.append(f"{avg:.0f} bits", style="bold " + p["accent"])
        self.query_one("#session", Static).update(out)

    def _render_meter(self, bits: float | None) -> None:
        p = self._p()
        segments = 30
        bar = Text(justify="center")
        if bits is None:
            bar.append("░" * segments, style=p["muted"])
            bar.append("  set options", style=p["muted"])
            self.query_one("#meter", Static).update(bar)
            self.query_one("#stats", Static).update(Text("no entropy yet — enable a character set", style=p["muted"], justify="center"))
            return
        ratio = min(1.0, max(0.0, bits / 128.0))
        filled = max(1, round(ratio * segments)) if bits > 0 else 0
        for i in range(segments):
            if i < filled:
                bar.append("█", style=_mix(p["accent"], p["accent2"], i / max(1, filled - 1)))
            else:
                bar.append("░", style=p["muted"])
        color = p["danger"] if bits < 45 else (p["accent2"] if bits < 80 else p["accent"])
        label = strength_label(bits)
        bar.append(f"  {label.upper()}", style="bold " + color)
        self.query_one("#meter", Static).update(bar)
        stats = Text(justify="center")
        stats.append("PREVIEW  ", style=p["muted"])
        stats.append(f"{bits:.1f} bits", style="bold " + color)
        stats.append(f"  ·  {label}  ·  scale 0–128 bits", style=p["muted"])
        self.query_one("#stats", Static).update(stats)

    def _refresh_preview(self) -> None:
        try:
            self._render_meter(self._preview_bits())
        except Exception:
            pass

    def _toggle_reveal(self) -> None:
        if not self._value:
            self._set_status("nothing to reveal yet", "err")
            return
        self._revealed = not self._revealed
        btn = self.query_one("#reveal", Button)
        btn.label = "Hide" if self._revealed else "Show"
        self._update_result()
        self._set_status("secret visible" if self._revealed else "secret masked", "")

    def _copy_secret(self) -> None:
        if not self._value:
            self.notify("nothing to copy — generate a password first")
            self._set_status("nothing to copy", "err")
            return
        # Same tool chain as the CLI (termux-clipboard-set first); the secret
        # travels through stdin only, never argv or a file.
        if set_clipboard(self._value):
            self.notify("copied to clipboard")
            self._set_status("copied to clipboard", "ok")
            return
        self.notify("clipboard unavailable — install termux-api (Termux) or xclip/xsel/wl-clipboard")
        self._set_status("clipboard unavailable — install termux-api or xclip/xsel/wl-clipboard", "err")

    def _set_status(self, message: str, kind: str) -> None:
        host = self.query_one("#status", Static)
        host.update(message)
        host.remove_class("status-ok")
        host.remove_class("status-err")
        if kind == "ok":
            host.add_class("status-ok")
        elif kind == "err":
            host.add_class("status-err")

    def _set_input(self, wid: str, value: str) -> None:
        self.query_one("#" + wid, Input).value = value

    def _set_flag(self, wid: str, value: bool) -> None:
        self.query_one("#" + wid, Checkbox).value = value

    def _apply_preset(self, preset: str) -> None:
        if preset == "preset-pin":
            self._set_input("length", "8")
            for wid, val in (("upper", False), ("lower", False), ("digits", True), ("symbols", False), ("ambig", False), ("similar", False)):
                self._set_flag(wid, val)
            self._set_input("custom", "")
            self._set_input("forbid", "")
            self._set_input("mindigits", "0")
            self._set_input("minsymbols", "0")
            self._set_mode("character")
            self._generate()
        elif preset in ("preset-wifi", "preset-vault"):
            self._set_input("length", "20" if preset == "preset-wifi" else "32")
            for wid in ("upper", "lower", "digits", "symbols", "ambig"):
                self._set_flag(wid, True)
            self._set_flag("similar", False)
            self._set_input("custom", "")
            self._set_input("forbid", "")
            self._set_input("mindigits", "0")
            self._set_input("minsymbols", "0")
            self._set_mode("character")
            self._generate()
        elif preset == "preset-xkcd":
            self._set_input("words", "5")
            self._set_input("sep", "-")
            self._set_flag("cap", True)
            self._set_flag("num", True)
            self._set_flag("sym", False)
            self._set_mode("passphrase")
            self._passphrase()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        if bid == "gen":
            self._set_mode("character")
            self._generate()
        elif bid == "phrase":
            self._set_mode("passphrase")
            self._passphrase()
        elif bid == "pron":
            self._set_mode("pronounceable")
            self._pronounceable()
        elif bid == "copy":
            self._copy_secret()
        elif bid == "reveal":
            self._toggle_reveal()
        elif bid == "help-btn":
            self.action_toggle_help()
        elif bid.startswith("preset-"):
            self._apply_preset(bid)

    def on_input_changed(self, event: Input.Changed) -> None:
        self._refresh_preview()

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        self._refresh_preview()


def run(theme: str = "greenit") -> None:
    PassagenApp(theme).run()
