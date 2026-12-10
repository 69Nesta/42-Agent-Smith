import signal
import sys
import traceback
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from types import FrameType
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

        signal.signal(signal.SIGALRM, self._handle_timeout)
        try:
            signal.alarm(self.config.max_execution_time_seconds)
            with (
                redirect_stdout(stdout),
                redirect_stderr(stderr),
                memory_limit(self.config.max_memory_mb),
            ):
                exec(compiled, self.namespace.get())
        except TimeoutError:
            stderr.write(
                f"TimeoutError: Execution exceeded the maximum allowed "
                f"time of {self.config.max_execution_time_seconds} seconds "
                "and was terminated.\n"
                "Hint: check for infinite loops or long-running operations.\n"
            )
        except MemoryError:
            stderr.write(
                f"MemoryError: Execution exceeded the memory limit of "
                f"{self.config.max_memory_mb} MB and was terminated.\n"
                "Hint: try processing your data in smaller chunks or avoid "
                "building very large objects.\n"
            )
        except ModuleNotFoundError as e:
            stderr.write(
                f"ModuleNotFoundError: No module named '{e.name}'.\n"
                "Hint: this module is not available in the execution "
                "environment.\n"
            )
        except ImportError as e:
            stderr.write(f"ImportError: {e}\n")
        except Exception:
            stderr.write(self._format_error(filename))
        finally:
            signal.alarm(0)

        return stdout.getvalue(), stderr.getvalue()

    @staticmethod
    def _format_error(filename: str) -> str:
        etype, exc, tb = sys.exc_info()
        while tb is not None and tb.tb_frame.f_code.co_filename != filename:
            tb = tb.tb_next
        return "".join(traceback.format_exception(etype, exc, tb))

    def _handle_timeout(self, _signum: int, _frame: FrameType | None) -> None:
        raise TimeoutError(
            "Execution timed out after "
            f"{self.config.max_execution_time_seconds} seconds."
        )

    def stop(self) -> None:
        pass
