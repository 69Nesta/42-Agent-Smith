import sys
import traceback
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from typing import ClassVar

from utils import memory_limit

from .sandbox_config import SandboxConfig
from .sandbox_namespace import Namespace


class SandboxCore:
    FILENAME: ClassVar[str] = "<sandbox>"
    config: SandboxConfig
    namespace: Namespace

    def __init__(self, config: SandboxConfig | None = None) -> None:
        self.config = config or SandboxConfig()
        self.namespace = Namespace(self.config)

    def start(self) -> None:
        pass

    def execute(self, code: str, filename: str = FILENAME) -> tuple[str, str]:
        stdout: StringIO = StringIO()
        stderr: StringIO = StringIO()

        try:
            compiled = compile(code, filename, "exec")
        except SyntaxError as e:
            return "", "".join(traceback.format_exception_only(type(e), e))

        try:
            # memory_limit is innermost so the limit is lifted before the
            # traceback is formatted below.
            with (
                redirect_stdout(stdout),
                redirect_stderr(stderr),
                memory_limit(self.config.max_memory_mb),
            ):
                exec(compiled, self.namespace.get())
        except Exception:  # includes MemoryError from the limit
            stderr.write(self._format_error(filename))

        return stdout.getvalue(), stderr.getvalue()

    @staticmethod
    def _format_error(filename: str) -> str:
        etype, exc, tb = sys.exc_info()
        while tb is not None and tb.tb_frame.f_code.co_filename != filename:
            tb = tb.tb_next
        return "".join(traceback.format_exception(etype, exc, tb))

    def stop(self) -> None:
        pass
