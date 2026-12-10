import shlex
import time
import traceback
from collections.abc import Callable
from typing import Any

from .sandbox_namespace import Namespace

Command = tuple[str, str, Callable[[list[str]], Any]]


class SandboxCommands:
    namespace: Namespace

    def __init__(self, namespace: Namespace) -> None:
        self.namespace = namespace

        self.commands = self._build()
        self.history = []
        self.timing = False
        self.table = {name: (desc, fn) for name, desc, fn in self.commands}

    def run(self, line: str) -> bool:
        try:
            parts = shlex.split(line[1:])
        except ValueError as e:
            print(f"Unknow command: {e}")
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

    def add_history(self, lines: list[str]) -> None:
        self.history.append("\n".join(lines).rstrip())

    def print_timing(self, value: float) -> None:
        if self.timing:
            print(f"[{(time.perf_counter() - value) * 1000:.2f} ms]")

    def _build(self) -> list[Command]:
        return [
            ("help", "list commands (/help <cmd> for details)", self._command_help),
            ("exit", "exit the sandbox", self._command_exit),
            ("clear", "clear the screen", self._command_clear),
            ("reset", "clear the namespace (variables, imports)", self._command_reset),
            ("vars", "list defined variables", self._command_vars),
            ("history", "display previous entries", self._command_history),
            ("time", "enable/disable execution timing", self._command_time),
        ]

    def _command_help(self, args: list[str]) -> None:
        if args:
            entry = self.table.get(args[0])
            if entry is None:
                print(f"commande not found : /{args[0]}")
            else:
                print(f"/{args[0]} : {entry[0]}")
            return
        for name, desc, _ in self.commands:
            print(f"  /{name:<8} {desc}")

    def _command_exit(self, args: list[str]) -> None:
        raise SystemExit

    def _command_clear(self, args: list[str]) -> None:
        print("\033[2J\033[H", end="")

    def _command_reset(self, args: list[str]) -> None:
        self.namespace.fresh_ns()

    def _command_vars(self, args: list[str]) -> None:
        shown = False
        for key, value in self.namespace.get().items():
            if key.startswith("__"):
                continue
            shown = True
            print(f"  {key}: {type(value).__name__} = {value!r:.60}")
        if not shown:
            print("  (no variables)")

    def _command_history(self, args: list[str]) -> None:
        for i, entry in enumerate(self.history, 1):
            first, *rest = entry.split("\n")
            print(f"  {i:>3}  {first}")
            for extra in rest:
                print(f"       {extra}")

    def _command_time(self, args: list[str]) -> None:
        self.timing = not self.timing
        print(f"Timing {'enabled' if self.timing else 'disabled'}")
