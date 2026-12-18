import traceback
from code import compile_command

from shared.errors.sandbox_errors import SandboxInterrupted
from utils.indent import IndentUtils
from utils.terminal import Colors

from .sandbox_core import SandboxCore
from .sandbox_motd import print_motd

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


class SandboxInteractive(SandboxCore):
    def interactive(self) -> None:
        # commands: SandboxCommands = SandboxCommands(self.namespace)
        print_motd()

        lines: list[str] = []
        index: int = 0
        indent: str = ""

        while True:
            bold, reset = _rl_escape(Colors.BOLD), _rl_escape(Colors.RESET)
            color: str = _rl_escape(Colors.GRAY if lines else Colors.MAGENTA)
            marker: str = "... " if lines else ">>> "
            if not _GNU_READLINE:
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
                line = ""

            # if not lines and line.startswith("/"):
            #     if not commands.run(line):
            #         break
            #     continue
            if not lines and line.strip() == "exit":
                print(f"{Colors.GRAY}{Colors.ITALIC}Exiting Sandbox...{Colors.RESET}")
                break

            lines.append(line)
            source: str = "\n".join(lines)
            filename: str = f"<sandbox-input-{index}>"
            try:
                index += 1
                code = compile_command(source, filename=filename, symbol="single")
            except (SyntaxError, ValueError, OverflowError):
                traceback.print_exc(limit=0)
                lines.clear()
                indent = ""
                continue

            if code is None:
                indent = IndentUtils.next_indent(lines) if line else ""
                continue

            indent = ""

            # commands.add_history(lines)
            lines.clear()

            # start = time.perf_counter()
            try:
                stdout, stderr = self.execute(source, filename=filename)
            except SandboxInterrupted as exc:
                if exc.stdout:
                    print(exc.stdout, end="")
                if exc.stderr:
                    print(exc.stderr, end="")
                print("\nKeyboardInterrupt")
                continue

            if stdout:
                print(stdout, end="")
            if stderr:
                print(stderr, end="")
            # commands.print_timing(start)
        self.stop()

    @staticmethod
    def _read_line(prompt: str, indent: str, lines: list[str]) -> str:
        """Read one line, auto-indented by `indent`."""
        if not indent or readline is None:
            return input(prompt)

        if _GNU_READLINE:

            def hook() -> None:
                readline.insert_text(indent)  # type: ignore
                readline.redisplay()  # type: ignore

            readline.set_pre_input_hook(hook)
            try:
                return input(prompt)
            finally:
                readline.set_pre_input_hook()

        line = input(prompt)
        if not line.strip() or line[0].isspace():
            return line
        clause = IndentUtils.first_word(line)
        if clause in IndentUtils.CLAUSE_OPENERS:
            new = IndentUtils.clause_indent(lines, indent, clause)

            redrawn = prompt.replace(f"... {indent}", f"... {new}")
            print(f"\033[1A\r\033[2K{redrawn}{line}")
            return new + line
        return indent + line
