"""Textual TUI for Passagen — an interactive password generator."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import Button, Checkbox, Footer, Header, Input, Label, Static

from .generator import entropy_bits, generate, passphrase, pronounceable


class PassagenApp(App):
    BINDINGS = [("q", "quit", "Quit")]

    def __init__(self) -> None:
        super().__init__()
        self._value = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield Vertical(
            Label("Password generator"),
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
            id="gen-form",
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


def run() -> None:
    PassagenApp().run()