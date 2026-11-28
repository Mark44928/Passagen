"""Textual TUI for Passagen — a polished, themeable password generator."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Checkbox, Footer, Header, Input, Label, Static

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
Screen { background: $surface; }
VerticalScroll { height: 1fr; }
#scroller { align-horizontal: center; }
#panel {
    width: 72;
    max-width: 92%;
    border: round $accent;
    padding: 1 2;
    background: $surface;
}
#title { text-style: bold; color: $accent; text-align: center; margin-bottom: 1; }
#result {
    border: round $accent;
    padding: 1 1;
    text-align: center;
    color: $text;
    min-height: 3;
    margin: 1 0;
}
#toggles { height: auto; margin: 1 0; }
Checkbox { margin: 0 2; color: $text; }
Input { border: round $accent; margin: 1 0; background: $surface; color: $text; }
Button { min-width: 20; margin: 1 1; background: $accent; color: $surface; border: none; }
Button:hover { background: $text; color: $surface; }
#gen { text-style: bold; }
"""


def theme_css(name: str) -> str:
    bg, fg, accent = THEMES.get(name, THEMES["greenit"])
    return (
        f"Screen {{ background: {bg}; }}\n"
        f"#panel {{ background: {bg}; border: round {accent}; }}\n"
        f"#title, #result {{ color: {accent}; }}\n"
        f"#result {{ color: {fg}; }}\n"
        f"Checkbox, Input {{ color: {fg}; background: {bg}; }}\n"
        f"Input {{ border: round {accent}; }}\n"
        f"Button {{ background: {accent}; color: {bg}; }}\n"
        f"Button:hover {{ background: {fg}; color: {bg}; }}\n"
    )


class PassagenApp(App):
    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self, theme: str = "greenit") -> None:
        super().__init__()
        self._value = ""
        self.CSS = BASE_CSS + theme_css(theme)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield VerticalScroll(
            Vertical(
                Label("🔐 Passagen — password generator", id="title"),
                Input(placeholder="length (default 16)", id="length"),
                Horizontal(
                    Checkbox("Upper", value=True, id="upper"),
                    Checkbox("Lower", value=True, id="lower"),
                    Checkbox("Digits", value=True, id="digits"),
                    Checkbox("Symbols", value=True, id="symbols"),
                    id="toggles",
                ),
                Checkbox("Exclude ambiguous (Il1O0o)", value=True, id="ambig"),
                Button("Generate", id="gen", variant="primary"),
                Horizontal(
                    Button("Passphrase", id="phrase"),
                    Button("Pronounceable", id="pron"),
                ),
                Static("", id="result"),
                Button("Copy", id="copy"),
                Horizontal(
                    Input(placeholder="theme: greenit/bluney/yellen/dracula/nord/mono", id="theme"),
                    Button("Apply", id="apply"),
                ),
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
        elif event.button.id == "apply":
            name = self.query_one("#theme", Input).value.strip().lower()
            self.CSS = BASE_CSS + theme_css(name)
            self.refresh_css()
            self._show(f"theme: {name if name in THEMES else 'greenit (default)'}")


def run(theme: str = "greenit") -> None:
    PassagenApp(theme).run()