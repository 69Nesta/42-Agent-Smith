import time
import traceback
from code import compile_command

from utils.terminal import Colors

from .sandbox_commands import SandboxCommands
from .sandbox_config import SandboxConfig
from .sandbox_core import SandboxCore
from .sandbox_namespace import Namespace

try:
    # Prefer real GNU readline when the optional `gnureadline` package is
    # installed (macOS): it supports editable auto-indent.
    import gnureadline as readline  # type: ignore[import-not-found]
except ImportError:
    try:
        # Importing readline hooks line editing (arrows, history) into input().
        import readline  # noqa: F401
    except ImportError:  # e.g. Windows without pyreadline
        readline = None

# macOS ships Python's readline backed by libedit, which mishandles the
# \001...\002 markers: it emits every escape code before the visible prompt,
# so the trailing RESET wipes the color. Only GNU readline needs them.
_GNU_READLINE: bool = readline is not None and "libedit" not in (readline.__doc__ or "")


def _rl_escape(code: object) -> str:
    """Mark an ANSI code as zero-width so GNU readline measures the prompt right."""
    return f"\001{code}\002" if _GNU_READLINE else str(code)


INDENT: str = " " * 4
_DEDENT_AFTER: tuple[str, ...] = ("return", "pass", "break", "continue", "raise")


def _indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def _first_word(line: str) -> str:
    return line.strip().split(maxsplit=1)[0].rstrip(":") if line.strip() else ""


def _next_indent(lines: list[str]) -> str:
    """Guess the indentation of the line following `lines`."""
    last = lines[-1]
    indent = _indent_of(last)
    code = last.split("#", 1)[0].rstrip()
    if code.endswith(":"):
        return indent + INDENT
    if _first_word(last) in _DEDENT_AFTER:
        return indent[: -len(INDENT)]
    return indent


# Which block headers each continuation clause can follow.
_CLAUSE_OPENERS: dict[str, tuple[str, ...]] = {
    "elif": ("if", "elif"),
    "else": ("if", "elif", "for", "while", "try", "except"),
    "except": ("try", "except"),
    "finally": ("try", "except", "else"),
    "case": ("match",),
}


def _clause_indent(lines: list[str], indent: str, clause: str) -> str:
    """Indent for an `else`/`except`/...: align it with the latest header it
    can continue, at or left of the current indent."""
    limit = len(indent)
    for prev in reversed(lines):
        header = _indent_of(prev)
        if len(header) > limit or not prev.strip():
            continue
        limit = len(header)  # only look at enclosing blocks from now on
        if _first_word(prev) in _CLAUSE_OPENERS[clause]:
            return header if clause != "case" else header + INDENT
    return indent[: -len(INDENT)]


class SandboxInteractive(SandboxCore):
    interactive_ns: Namespace
    commands: SandboxCommands

    def __init__(self, config: SandboxConfig | None = None) -> None:
        super().__init__(config)

        self.interactive_ns = Namespace(self.config)
        self.commands = SandboxCommands(self.interactive_ns)

    def interactive(self) -> None:
        self.interactive_ns.fresh_ns()
        lines: list[str] = []
        index: int = 0
        indent: str = ""

        while True:
            bold, reset = _rl_escape(Colors.BOLD), _rl_escape(Colors.RESET)
            color = _rl_escape(Colors.GRAY if lines else Colors.MAGENTA)
            marker = "... " if lines else ">>> "
            if not _GNU_READLINE:
                # libedit can't pre-fill the input line: show the indent in
                # the prompt (before RESET, or libedit misplaces the cursor)
                # and prepend it to what the user types instead.
                marker += indent
            prompt = f"{bold}{color}{marker}{reset}"

            try:
                line = self._read_line(prompt, indent, lines)
            except EOFError:
                print()
                break
            except KeyboardInterrupt:
                print("\nKeyboardInterrupt")
                lines.clear()
                indent = ""
                continue

            if not line.strip():
                line = ""  # a blank (or indent-only) line closes the block

            if not lines and line.startswith("/"):
                if not self.commands.run(line):
                    break
                continue

            lines.append(line)
            source = "\n".join(lines)

            try:
                index += 1
                code = compile_command(
                    source, filename=f"<python-input-{index}>", symbol="single"
                )
            except (SyntaxError, ValueError, OverflowError):
                traceback.print_exc(limit=0)
                lines.clear()
                indent = ""
                continue

            if code is None:
                indent = _next_indent(lines) if line else ""
                continue

            indent = ""

            self.commands.add_history(lines)
            lines.clear()

            start = time.perf_counter()
            try:
                exec(code, self.interactive_ns.get())
            except Exception:
                traceback.print_exc()
            self.commands.print_timing(start)

    @staticmethod
    def _read_line(prompt: str, indent: str, lines: list[str]) -> str:
        """Read one line, auto-indented by `indent`."""
        if not indent or readline is None:
            return input(prompt)

        if _GNU_READLINE:
            # Pre-fill the line with the indent; it stays editable.
            def hook() -> None:
                readline.insert_text(indent)
                readline.redisplay()

            readline.set_pre_input_hook(hook)
            try:
                return input(prompt)
            finally:
                readline.set_pre_input_hook()

        line = input(prompt)
        if not line.strip() or line[0].isspace():
            return line  # typed own indentation: taken as absolute
        clause = _first_word(line)
        if clause in _CLAUSE_OPENERS:
            new = _clause_indent(lines, indent, clause)
            # Redraw the line we just echoed at its real (dedented) position.
            redrawn = prompt.replace(f"... {indent}", f"... {new}")
            print(f"\033[1A\r\033[2K{redrawn}{line}")
            return new + line
        return indent + line
