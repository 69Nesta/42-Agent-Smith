from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Markdown

from utils import Utils

from .code_block import CodeBlock


class AgentMessage(Vertical):
    """Agent answer: Markdown text with code blocks as CodeBlock widgets."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.text = text

    def compose(self) -> ComposeResult:
        pos = 0
        for block in Utils.extract_code(self.text):
            start = block.first_character_index - 3
            if before := self.text[pos:start].strip():
                yield Markdown(before)
            yield CodeBlock(block.content, block.language)
            pos = block.last_character_index + 3
        if rest := self.text[pos:].strip():
            yield Markdown(rest)
