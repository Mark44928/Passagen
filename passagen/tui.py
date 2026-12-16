"""Textual TUI for Passagen — a polished, themeable password generator."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.css.stylesheet import Stylesheet
from textual.widgets import (
    Button,
    Checkbox,
    Footer,
    Header,
    Input,
    Label,
    Static,
)

from .clipboard import set_clipboard
from .generator import entropy_bits, generate, passphrase, pronounceable

THEMES = {
    "greenit": ("#0C1F17", "#C9E4CE", "#7BD88F"),
    "bluney": ("#0E1B2E", "#D5E5F2", "#7DBBFF"),
    "yellen": ("#171408", "#F3E8B8", "#F2D14E"),
    "dracula": ("#282A36", "#F8F8F2", "#BD93F9"),
    "nord": ("#2E3440", "#D8DEE9", "#88C0D0"),
    "mono": ("#121212", "#E0E0E0", "#AAAAAA"),
}

BASE_CSS = """
#panel { height: 1fr; padding: 1 2; }
#title { height: 1; text-align: center; margin-bottom: 1; }
#result { height: 3; text-align: center; margin: 1 0; }
Input { height: 3; margin: 0 0 1 0; }
Checkbox { height: 1; margin: 0 0 0 1; }
Button { height: 3; width: 100%; margin: 1 0; content-align: center middle; }
Select { height: 3; margin: 1 2; width: 100%; }
"""


def theme_css(name: str) -> str:
    bg, fg, accent = THEMES.get(name, THEMES["greenit"])
    return (
        f"Screen {{ background: {bg}; }}\n"
        f"#panel {{ background: {bg}; }}\n"
        f"#title {{ color: {accent}; }}\n"
        f"#result {{ color: {fg}; border: round {accent}; }}\n"
        f"Checkbox {{ color: {fg}; }}\n"
        f"Input {{ background: {bg}; color: {fg}; border: round {accent}; }}\n"
        f"Button {{ background: {accent}; color: {bg}; }}\n"
        f"Button:hover {{ background: {fg}; color: {bg}; }}\n"
        f"Select {{ background: {bg}; color: {fg}; border: round {accent}; }}\n"
    )


class PassagenApp(App):
    BINDINGS = [("g", "quick_generate", "Generate"), ("t", "cycle_theme", "Theme"), ("q", "quit", "Quit")]

    def __init__(self, theme: str = "greenit") -> None:
        super().__init__()
        self._value = ""
        self._theme = theme if theme in THEMES else "greenit"
        self.CSS = BASE_CSS + theme_css(self._theme)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield VerticalScroll(
            Label(f"🔐 Passagen — password generator · {self._theme}", id="title"),
            Input(placeholder="length (default 16)", id="length"),
            Checkbox("Uppercase", value=True, id="upper"),
            Checkbox("Lowercase", value=True, id="lower"),
            Checkbox("Digits", value=True, id="digits"),
            Checkbox("Symbols", value=True, id="symbols"),
            Checkbox("Exclude ambiguous (Il1O0o)", value=True, id="ambig"),
            Button("Generate", id="gen", variant="primary"),
            Button("Passphrase", id="phrase"),
            Button("Pronounceable", id="pron"),
            Static("", id="result"),
            Button("Copy", id="copy"),
            id="panel",
        )
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_css()
        self.call_after_refresh(self.query_one("#panel", VerticalScroll).focus)

    def action_cycle_theme(self) -> None:
        names = list(THEMES)
        self._theme = names[(names.index(self._theme) + 1) % len(names)]
        sheet = Stylesheet()
        sheet.add_source(BASE_CSS + theme_css(self._theme))
        self.stylesheet = sheet
        self.refresh_css()
        self.query_one("#title", Label).update(f"🔐 Passagen — password generator · {self._theme}")

    def action_quick_generate(self) -> None:
        self._generate()

    def _generate(self) -> None:
        o = self._opts()
        try:
            pw = generate(self._length(), o["upper"], o["lower"], o["digits"], o["symbols"], o["exclude_ambiguous"])
            bits = entropy_bits(self._length(), o["upper"], o["lower"], o["digits"], o["symbols"], o["exclude_ambiguous"])
        except ValueError as exc:
            # e.g. every character set unchecked: show the reason instead of
            # crashing, and drop any stale secret from the copy buffer.
            self._show_error(str(exc))
            return
        self._show(pw, f"{bits:.0f} bits")

    def _length(self) -> int:
        raw = self.query_one("#length", Input).value.strip()
        # isdigit() also accepts unicode digits (e.g. "²") that int() rejects,
        # and 0 / out-of-range values must not reach generate().
        try:
            value = int(raw)
        except ValueError:
            return 16
        return value if 1 <= value <= 256 else 16

    def _opts(self):
        return dict(
            upper=self.query_one("#upper", Checkbox).value,
            lower=self.query_one("#lower", Checkbox).value,
            digits=self.query_one("#digits", Checkbox).value,
            symbols=self.query_one("#symbols", Checkbox).value,
            exclude_ambiguous=self.query_one("#ambig", Checkbox).value,
        )

    def _show(self, value: str, suffix: str = "") -> None:
        # _value holds the raw secret only (never the display suffix), so Copy
        # cannot accidentally include the entropy annotation.
        self._value = value
        display = f"{value}  ({suffix})" if suffix else value
        self.query_one("#result", Static).update(display)

    def _show_error(self, message: str) -> None:
        self._value = ""
        self.query_one("#result", Static).update(message)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "gen":
            self._generate()
        elif event.button.id == "phrase":
            self._show(passphrase(4))
        elif event.button.id == "pron":
            self._show(pronounceable(self._length()))
        elif event.button.id == "copy":
            if not self._value:
                self.notify("nothing to copy — generate a password first")
                return
            # Same tool chain as the CLI (termux-clipboard-set first); the
            # secret travels through stdin only, never argv or a file.
            if set_clipboard(self._value):
                self.notify("copied to clipboard")
            else:
                self.notify(
                    "clipboard unavailable — install termux-api (Termux) "
                    "or xclip/xsel/wl-clipboard"
                )

def run(theme: str = "greenit") -> None:
    PassagenApp(theme).run()