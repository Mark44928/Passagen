"""Textual TUI for Passagen."""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, DataTable, Footer, Header, Input, Label, Static

from .generator import entropy_bits, generate, passphrase, pronounceable
from .html_export import export_html
from .vault import Vault


class GenScreen(ModalScreen[None]):
    def __init__(self) -> None:
        super().__init__()
        self._value = ""

    def compose(self) -> ComposeResult:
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
            Button("Close", id="close"),
            id="gen-form",
        )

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
                self.app.copy_to_clipboard(self._value.split("  (")[0])
        else:
            self.dismiss()


class AddScreen(ModalScreen[dict | None]):
    def compose(self) -> ComposeResult:
        yield Vertical(
            Label("New entry"),
            Input(placeholder="title", id="title"),
            Input(placeholder="username", id="username"),
            Input(placeholder="password", id="password"),
            Input(placeholder="url", id="url"),
            Input(placeholder="notes", id="notes"),
            Button("Generate password", id="gen"),
            Button("Save", id="save", variant="primary"),
            Button("Cancel", id="cancel"),
            id="add-form",
        )

    def on_button_pressed(self, event: Button.ButtonPressed) -> None:
        if event.button.id == "save":
            self.dismiss({k: self.query_one(f"#{k}", Input).value for k in ("title", "username", "password", "url", "notes")})
        elif event.button.id == "gen":
            self.query_one("#password", Input).value = generate()
        else:
            self.dismiss(None)


class PassagenApp(App):
    BINDINGS = [
        ("g", "generate", "Generate"),
        ("a", "add", "Add"),
        ("d", "delete", "Delete"),
        ("c", "copy", "Copy password"),
        ("e", "export", "Export HTML"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self, vault: Vault):
        super().__init__()
        self.vault = vault

    def compose(self) -> ComposeResult:
        yield Header()
        yield Input(placeholder="search…", id="search")
        yield DataTable(id="entries")
        yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#entries", DataTable)
        table.add_columns("Title", "Username", "URL")
        self.refresh_table()

    def refresh_table(self) -> None:
        table = self.query_one("#entries", DataTable)
        table.clear()
        q = self.query_one("#search", Input).value.lower()
        for i, e in enumerate(self.vault.entries):
            if q and q not in (e["title"] + e["username"] + e.get("url", "")).lower():
                continue
            table.add_row(e["title"], e["username"], e.get("url", ""), key=str(i))

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search":
            self.refresh_table()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        self._selected = event.cursor_row

    def action_add(self) -> None:
        def done(entry: dict | None) -> None:
            if entry and entry["title"]:
                self.vault.add(entry)
                self.refresh_table()
        self.push_screen(AddScreen(), done)

    def action_generate(self) -> None:
        self.push_screen(GenScreen())

    def action_delete(self) -> None:
        table = self.query_one("#entries", DataTable)
        if table.row_count:
            idx = int(table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value)
            self.vault.delete(idx)
            self.refresh_table()

    def action_copy(self) -> None:
        table = self.query_one("#entries", DataTable)
        if table.row_count:
            idx = int(table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value)
            pw = self.vault.entries[idx]["password"]
            self.copy_to_clipboard(pw)
            self.query_one("#status", Static).update("Password copied!")

    def action_export(self) -> None:
        path = "passagen-export.html"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(export_html(self.vault.entries))
        self.query_one("#status", Static).update(f"Exported to {path}")


def run(vault: Vault) -> None:
    PassagenApp(vault).run()