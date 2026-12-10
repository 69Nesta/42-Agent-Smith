"""Message of the day shown when the interactive sandbox starts."""

# ruff: noqa: E501  (ASCII art rows are wider than the line limit)

import os
import shutil
import sys

from utils.terminal import Colors

# Title: figlet "ANSI Shadow". Subtitle: figlet "Bulbhead".
_TITLE: list[str] = [
    " █████╗  ██████╗ ███████╗███╗   ██╗████████╗    ███████╗███╗   ███╗██╗████████╗██╗  ██╗",
    "██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝    ██╔════╝████╗ ████║██║╚══██╔══╝██║  ██║",
    "███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║       ███████╗██╔████╔██║██║   ██║   ███████║",
    "██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║       ╚════██║██║╚██╔╝██║██║   ██║   ██╔══██║",
    "██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║       ███████║██║ ╚═╝ ██║██║   ██║   ██║  ██║",
    "╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝       ╚══════╝╚═╝     ╚═╝╚═╝   ╚═╝   ╚═╝  ╚═╝",
]
_TITLE_TOP: list[str] = [
    " █████╗  ██████╗ ███████╗███╗   ██╗████████╗",
    "██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝",
    "███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║",
    "██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║",
    "██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║",
    "╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝",
]
_TITLE_BOTTOM: list[str] = [
    "███████╗███╗   ███╗██╗████████╗██╗  ██╗",
    "██╔════╝████╗ ████║██║╚══██╔══╝██║  ██║",
    "███████╗██╔████╔██║██║   ██║   ███████║",
    "╚════██║██║╚██╔╝██║██║   ██║   ██╔══██║",
    "███████║██║ ╚═╝ ██║██║   ██║   ██║  ██║",
    "╚══════╝╚═╝     ╚═╝╚═╝   ╚═╝   ╚═╝  ╚═╝",
]
_SUBTITLE: list[str] = [
    " ___    __    _  _  ____  ____  _____  _  _",
    "/ __)  /__\\  ( \\( )(  _ \\(  _ \\(  _  )( \\/ )",
    "\\__ \\ /(__)\\  )  (  )(_) )) _ < )(_)(  )  (",
    "(___/(__)(__)(_)\\_)(____/(____/(_____)(_/\\_)",
]

_HINT = "/help  Show available commands   |   /exit  Exit the sandbox"

# Gradient stops (RGB), left to right: violet -> purple -> hot pink.
_STOPS: list[tuple[int, int, int]] = [(120, 60, 255), (190, 70, 240), (255, 80, 180)]

# Double-line box-drawing pieces.
_TL, _TR, _BL, _BR, _H, _V = "╔", "╗", "╚", "╝", "═", "║"


def _lerp_color(t: float) -> tuple[int, int, int]:
    """Color at position `t` (0..1) along the gradient stops."""
    t = min(max(t, 0.0), 1.0) * (len(_STOPS) - 1)
    i = min(int(t), len(_STOPS) - 2)
    f = t - i
    a, b = _STOPS[i], _STOPS[i + 1]
    return tuple(round(a[k] + (b[k] - a[k]) * f) for k in range(3))  # type: ignore[return-value]


def _paint(rows: list[str], muted: set[int]) -> str:
    """Color rows with a diagonal truecolor gradient.

    Rows in `muted` keep the gradient on their border only; their content
    is drawn in gray italic.
    """
    width = max(len(r) for r in rows)
    span = max(width + len(rows) * 2, 1)
    out: list[str] = []
    for y, row in enumerate(rows):
        parts: list[str] = []
        for x, ch in enumerate(row):
            if y in muted and 0 < x < len(row) - 1:
                parts.append(f"{Colors.GRAY}{Colors.ITALIC}{ch}{Colors.RESET}")
            elif ch == " ":
                parts.append(ch)
            else:
                r, g, b = _lerp_color((x + y * 2) / span)
                parts.append(f"{Colors.BOLD}\033[38;2;{r};{g};{b}m{ch}")
        out.append("".join(parts) + str(Colors.RESET))
    return "\n".join(out)


def _boxed(art: list[str], pad: int = 4) -> tuple[list[str], set[int]]:
    """Frame title, subtitle and hint in a double-line rectangle.

    Returns the rows and the indexes of rows to render muted.
    """
    inner = max(len(r) for r in art + _SUBTITLE + [_HINT]) + pad * 2

    def line(text: str = "", center: bool = False) -> str:
        body = text.center(inner) if center else (" " * pad + text).ljust(inner)
        return _V + body + _V

    art_width = max(len(r) for r in art)
    sub_width = max(len(r) for r in _SUBTITLE)
    rows = [_TL + _H * inner + _TR, line()]
    rows += [line(r.ljust(art_width), center=True) for r in art]
    rows += [line()]
    rows += [line(r.ljust(sub_width), center=True) for r in _SUBTITLE]
    rows += [line(), line(_HINT, center=True), line()]
    rows += [_BL + _H * inner + _BR]
    return rows, {len(rows) - 3}


def motd() -> str:
    """Build the banner, stacking the title when the terminal is narrow."""
    columns = shutil.get_terminal_size().columns
    rows, muted = _boxed(_TITLE)
    if len(rows[0]) > columns:
        rows, muted = _boxed(_TITLE_TOP + [""] + _TITLE_BOTTOM)
    if len(rows[0]) > columns:
        rows, muted = ["AGENT SMITH — sandbox", _HINT], {1}

    if sys.stdout.isatty() and "NO_COLOR" not in os.environ:
        return "\n" + _paint(rows, muted) + "\n"
    return "\n" + "\n".join(rows) + "\n"


def print_motd() -> None:
    print(motd())
