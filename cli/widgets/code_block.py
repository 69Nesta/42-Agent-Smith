from rich.syntax import Syntax
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Label, Static

from .copy_button import CopyButton
from .toggle_button import ToggleButton

COLLAPSE_LINES = 15


class CodeBlock(Vertical):
    """Code block with a copy icon, collapsed when longer than COLLAPSE_LINES."""

    def __init__(self, code: str, language: str) -> None:
        super().__init__()
        self.code = code.rstrip("\n")
        self.language = language
        self.n_lines = self.code.count("\n") + 1
        self.long = self.n_lines > COLLAPSE_LINES
        self.set_class(self.long, "collapsed")

    def compose(self) -> ComposeResult:
        with Horizontal(classes="code-header"):
            yield Label(self.language, classes="code-lang")
            yield CopyButton("⧉ copy", classes="code-copy")
        yield Static(
            Syntax(self.code, self.language, theme="monokai", word_wrap=True),
            classes="code-body",
        )
        if self.long:
            yield ToggleButton(self._toggle_label(), classes="code-toggle")

    def _toggle_label(self) -> str:
        if self.has_class("collapsed"):
            return f"▼ see more ({self.n_lines - COLLAPSE_LINES} more lines)"
        return "▲ see less"

    def on_copy_button_pressed(self) -> None:
        self.app.copy_to_clipboard(self.code)
        self.app.notify("Code copied to clipboard", timeout=2)

    def on_toggle_button_pressed(self) -> None:
        self.toggle_class("collapsed")
        self.query_one(ToggleButton).update(self._toggle_label())
