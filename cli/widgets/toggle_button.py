from textual.message import Message
from textual.widgets import Static


class ToggleButton(Static):
    """Clickable "see more / see less" arrow, posts ToggleButton.Pressed."""

    class Pressed(Message):
        pass

    def on_click(self) -> None:
        self.post_message(self.Pressed())
