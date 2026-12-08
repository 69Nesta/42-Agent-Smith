import sys
import traceback
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from typing import ClassVar

from .safe_builtins import build_builtins
from .sandbox_config import SandboxConfig


class Sandbox:
    FILENAME: ClassVar[str] = "<sandbox>"
    config: SandboxConfig

    def __init__(
        self,
        config: SandboxConfig | None = None
    ) -> None:
        self.config = config or SandboxConfig()

        self.namespace: dict = {
            '__builtins__': build_builtins(),
            '__name__': '__sandbox__',
        }

    def start(self) -> None:
        pass

    def execute(self, code: str) -> tuple[str, str]:
        stdout: StringIO = StringIO()
        stderr: StringIO = StringIO()

        try:
            compiled = compile(code, self.FILENAME, 'exec')
        except SyntaxError as e:
            return '', ''.join(traceback.format_exception_only(type(e), e))

        try:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exec(compiled, self.namespace)
        except Exception:
            stderr.write(self._format_error())

        return stdout.getvalue(), stderr.getvalue()

    def _format_error(self) -> str:
        etype, exc, tb = sys.exc_info()
        while tb is not None and tb.tb_frame.f_code.co_filename != self.FILENAME:
            tb = tb.tb_next
        return "".join(traceback.format_exception(etype, exc, tb))

    def stop(self) -> None:
        pass
