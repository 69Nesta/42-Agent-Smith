import time
import traceback
from code import compile_command

from utils.terminal import Colors

from .sandbox_commands import SandboxCommands
from .sandbox_config import SandboxConfig
from .sandbox_core import SandboxCore
from .sandbox_namespace import Namespace

try:
    # Importing readline hooks line editing (arrows, history) into input().
    import readline  # noqa: F401
except ImportError:  # e.g. Windows without pyreadline
    readline = None

# macOS ships Python's readline backed by libedit, which mishandles the
# \001...\002 markers: it emits every escape code before the visible prompt,
# so the trailing RESET wipes the color. Only GNU readline needs them.
_GNU_READLINE: bool = readline is not None and "libedit" not in (
    readline.__doc__ or ""
)


def _rl_escape(code: object) -> str:
    """Mark an ANSI code as zero-width so GNU readline measures the prompt right."""
    return f"\001{code}\002" if _GNU_READLINE else str(code)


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

        while True:
            bold, reset = _rl_escape(Colors.BOLD), _rl_escape(Colors.RESET)
            prompt = (
                f"{bold}{_rl_escape(Colors.GRAY)}... {reset}"
                if lines
                else f"{bold}{_rl_escape(Colors.MAGENTA)}>>> {reset}"
            )

            try:
                line = input(prompt)
            except EOFError:
                print()
                break
            except KeyboardInterrupt:
                print("\nKeyboardInterrupt")
                lines.clear()
                continue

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
                continue

            if code is None:
                continue

            self.commands.add_history(lines)
            lines.clear()

            start = time.perf_counter()
            try:
                exec(code, self.interactive_ns.get())
            except Exception:
                traceback.print_exc()
            self.commands.print_timing(start)
