import shlex
import time
import traceback
from code import compile_command
from collections.abc import Callable
from typing import Any

from utils.terminal import Colors

from .sandbox_config import SandboxConfig
from .sandbox_core import SandboxCore
from .sandbox_namespace import Namespace

Command = tuple[str, str, Callable[[list[str]], Any]]

class SandboxInteractive(SandboxCore):
    history: list[str]
    timing: bool
    commands: list[Command]
    table: dict[str, tuple[str, Callable[[list[str]], Any]]]
    interactive_ns: Namespace

    def __init__(self, config: SandboxConfig | None = None) -> None:
        super().__init__(config)

        self.commands = self._build_commands()
        self.history = []
        self.timing = False
        self.table = {
            name: (desc, fn)
            for name, desc, fn in self.commands
        }
        self.interactive_ns = Namespace(self.config)

    def interactive(self) -> None:
        self.interactive_ns.fresh_ns()
        lines: list[str] = []
        index: int = 0

        while True:
            prompt = (
                f'{Colors.BOLD}{Colors.GRAY}... {Colors.RESET}'
                if lines else
                f'{Colors.BOLD}{Colors.MAGENTA}>>> {Colors.RESET}'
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
                if not self.run_command(line):
                    break
                continue

            lines.append(line)
            source = "\n".join(lines)

            try:
                index += 1
                code = compile_command(
                    source,
                    filename=f'<python-input-{index}>',
                    symbol='single'
                )
            except (SyntaxError, ValueError, OverflowError):
                traceback.print_exc(limit=0)
                lines.clear()
                continue

            if code is None:
                continue

            self.history.append("\n".join(lines).rstrip())
            lines.clear()
            start = time.perf_counter()
            try:
                exec(code, self.interactive_ns.get())
            except Exception:
                traceback.print_exc()
            if self.timing:
                print(f"[{(time.perf_counter() - start) * 1000:.2f} ms]")

    def run_command(self, line) -> bool:
        try:
            parts = shlex.split(line[1:])
        except ValueError as e:
            print(f"commande invalide : {e}")
            return True
        if not parts:
            return True
        name, args = parts[0], parts[1:]
        entry = self.table.get(name)
        if entry is None:
            print(f"Unknown command: /{name} (try /help)")
            return True
        try:
            entry[1](args)
        except SystemExit:
            return False
        except Exception:
            traceback.print_exc()
        return True

    def _build_commands(self) -> list[Command]:
        return [
            ("help", "list commands (/help <cmd> for details)", self.cmd_help),
            ("exit", "exit the sandbox", self.cmd_exit),
            ("clear", "clear the screen", self.cmd_clear),
            ("reset", "clear the namespace (variables, imports)", self.cmd_reset),
            ("vars", "list defined variables", self.cmd_vars),
            ("history", "display previous entries", self.cmd_history),
            ("time", "enable/disable execution timing", self.cmd_time),
        ]

    def cmd_help(self, args: list[str]) -> None:
        if args:
            entry = self.table.get(args[0])
            if entry is None:
                print(f"commande not found : /{args[0]}")
            else:
                print(f"/{args[0]} : {entry[0]}")
            return
        for name, desc, _ in self.commands:
            print(f"  /{name:<8} {desc}")

    def cmd_exit(self, args: list[str]) -> None:
        raise SystemExit

    def cmd_clear(self, args: list[str]) -> None:
        print("\033[2J\033[H", end="")

    def cmd_reset(self, args: list[str]) -> None:
        self.interactive_ns.fresh_ns()

    def cmd_vars(self, args: list[str]) -> None:
        shown = False
        for key, value in self.interactive_ns.get().items():
            if key.startswith("__"):
                continue
            shown = True
            print(f"  {key}: {type(value).__name__} = {value!r:.60}")
        if not shown:
            print("  (no variables)")

    def cmd_history(self, args: list[str]) -> None:
        for i, entry in enumerate(self.history, 1):
            first, *rest = entry.split("\n")
            print(f"  {i:>3}  {first}")
            for extra in rest:
                print(f"       {extra}")

    def cmd_time(self, args: list[str]) -> None:
        self.timing = not self.timing
        print(f"Timing {'enabled' if self.timing else 'disabled'}")
