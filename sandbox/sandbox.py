import traceback
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

from .sandbox_config import SandboxConfig
from .safe_builtins import SAFE_BUILTINS

class Sandbox:
    config: SandboxConfig

    def __init__(
        self,
        config: SandboxConfig | None = None
    ) -> None:
        self.config = config or SandboxConfig()

    def start(self) -> None:
        pass

    def execute(self, code: str) -> tuple[str, str]:
        stdout: StringIO = StringIO()
        stderr: StringIO = StringIO()

        namespace = {'__builtins__' : None}
        locals = {'dir': dir, 'print': print}
        try:
            with redirect_stderr(stderr), redirect_stdout(stdout):
                exec(code, namespace, locals)
        except Exception:
            stderr.write(traceback.format_exc())

        return (stdout.getvalue(), stderr.getvalue())

    def stop(self) -> None:
        pass
