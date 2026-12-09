from textual.message import Message
from textual.widgets import Static


class CopyButton(Static):
    """Clickable "copy" icon, posts CopyButton.Pressed."""

    class Pressed(Message):
        pass

    def on_click(self) -> None:
        self.post_message(self.Pressed())
