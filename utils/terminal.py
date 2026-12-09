"""ANSI styling helpers for terminal output."""

from enum import Enum


class Colors(Enum):
    """Enum mapping symbolic names to ANSI escape codes.

    The enum values are string sequences that can be used to style
    terminal output. Converting the enum to string returns the raw escape
    sequence.
    """

    RESET = "\033[0m"

    BLACK = "\033[30m"
    GRAY = "\033[90m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    ITALIC = "\033[3m"

    def __str__(self) -> str:
        """Return the raw ANSI escape sequence for the enum value.

        Returns:
            str: The escape sequence string for terminal styling.
        """
        return self.value


class TerminalStyler:
    """Provide terminal styling helpers for line control and colors."""

    @staticmethod
    def clear_current_line() -> None:
        """Clear the current terminal line and move cursor to line start.

        Returns
        -------
        None
            Writes ANSI control sequences to stdout.
        """
        print("\x1b[2K\x1b[G", end="", flush=True)

    @staticmethod
    def colored_text(colors: list[Colors], text: str) -> str:
        """Wrap text with ANSI color/style sequences.

        Parameters
        ----------
        colors : list[Colors]
            Ordered list of styles to apply.
        text : str
            Text to format.

        Returns
        -------
        str
            Styled text including a trailing reset sequence.
        """
        rendered_text: str = "".join([color.value for color in colors])
        rendered_text += text
        rendered_text += Colors.RESET.value
        return rendered_text
