import builtins
import sys
import traceback
from collections.abc import Mapping, Sequence
from contextlib import redirect_stderr, redirect_stdout
from fnmatch import fnmatch
from io import StringIO
from types import ModuleType
from typing import Any, ClassVar

from .safe_builtins import SAFE_BUILTINS
from .sandbox_config import SandboxConfig


class Sandbox:
    FILENAME: ClassVar[str] = "<sandbox>"
    config: SandboxConfig
    namespace: dict[str, Any]

    def __init__(
        self,
        config: SandboxConfig | None = None
    ) -> None:
        self.config = config or SandboxConfig()

        self.namespace = {
            '__builtins__': self._build_builtins(),
            '__name__': '__sandbox__',
        }

    def _build_builtins(self) -> dict[str, Any]:
        _builtins: dict[str, Any] = {
            name: getattr(builtins, name) for name in SAFE_BUILTINS
        }
        def safe_import(
            name: str,
            globals: Mapping[str, object] | None = None,
            locals: Mapping[str, object] | None = None,
            fromlist: Sequence[str] | None = (),
            level: int = 0
        ) -> ModuleType:
            is_allowed: bool = any(
                fnmatch(name, pattern)
                for pattern in self.config.authorized_imports
            )
            if not is_allowed:
                raise ImportError(f'Blocked import of {name}')
            return __import__(
                name,
                globals=globals,
                locals=locals,
                fromlist=fromlist,
                level=level
            )

        _builtins.update({
            '__import__': safe_import
        })
        return _builtins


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
        return ''.join(traceback.format_exception(etype, exc, tb))

    def stop(self) -> None:
        pass
