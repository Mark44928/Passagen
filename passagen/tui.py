"""Textual TUI for Passagen — a polished, themeable password generator."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.css.stylesheet import Stylesheet
from textual.widgets import Button, Checkbox, Footer, Header, Input, Label, Select, Static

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
VerticalScroll { height: 1fr; }
#scroller { align-horizontal: center; }
#panel { width: 100%; max-width: 90%; padding: 1 1; height: auto; }
#title { height: 1; text-style: bold; text-align: center; margin-bottom: 1; }
#result { padding: 0 0; text-align: center; height: 3; margin: 1 0; width: 100%; }
Checkbox { margin: 0 0; height: 1; }
Input { margin: 1 0; width: 100%; height: 3; }
Button { margin: 1 0; width: 100%; height: 3; }
Select { height: auto; margin: 1 0; width: 100%; }
#gen { text-style: bold; }
"""


def theme_css(name: str) -> str:
    bg, fg, accent = THEMES.get(name, THEMES["greenit"])
    return (
        f"Screen {{ background: {bg}; }}\n"
        f"#panel {{ background: {bg}; border: round {accent}; }}\n"
        f"#title {{ color: {accent}; }}\n"
        f"#result {{ color: {fg}; border: round {accent}; }}\n"
        f"Checkbox {{ color: {fg}; }}\n"
        f"Input {{ background: {bg}; color: {fg}; border: round {accent}; }}\n"
        f"Button {{ background: {accent}; color: {bg}; }}\n"
        f"Button:hover {{ background: {fg}; color: {bg}; }}\n"
    )


class PassagenApp(App):
    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self, theme: str = "greenit") -> None:
        super().__init__()
        self._value = ""
        self._theme = theme if theme in THEMES else "greenit"
        self.CSS = BASE_CSS + theme_css(self._theme)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield VerticalScroll(
            Vertical(
                Label("🔐 Passagen — password generator", id="title"),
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
                Select(options=[(n.capitalize(), n) for n in THEMES], value=self._theme, id="theme", allow_blank=False),
                id="panel",
            ),
            id="scroller",
        )
        yield Footer()

    def _length(self) -> int:
        raw = self.query_one("#length", Input).value.strip()
        return int(raw) if raw.isdigit() else 16

    def _opts(self):
        return dict(
            upper=self.query_one("#upper", Checkbox).value,
            lower=self.query_one("#lower", Checkbox).value,
            digits=self.query_one("#digits", Checkbox).value,
            symbols=self.query_one("#symbols", Checkbox).value,
            exclude_ambiguous=self.query_one("#ambig", Checkbox).value,
        )

    def _show(self, value: str) -> None:
        self._value = value
        self.query_one("#result", Static).update(value)

    def on_button_pressed(self, event: Button.ButtonPressed) -> None:
        if event.button.id == "gen":
            o = self._opts()
            pw = generate(self._length(), o["upper"], o["lower"], o["digits"], o["symbols"], o["exclude_ambiguous"])
            bits = entropy_bits(self._length(), o["upper"], o["lower"], o["digits"], o["symbols"], o["exclude_ambiguous"])
            self._show(f"{pw}  ({bits:.0f} bits)")
        elif event.button.id == "phrase":
            self._show(passphrase(4))
        elif event.button.id == "pron":
            self._show(pronounceable(self._length()))
        elif event.button.id == "copy":
            if self._value:
                self.copy_to_clipboard(self._value.split("  (")[0])

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "theme":
            sheet = Stylesheet()
            sheet.add_source(BASE_CSS + theme_css(event.value))
            self.stylesheet = sheet
            self.refresh_css()


def run(theme: str = "greenit") -> None:
    PassagenApp(theme).run()