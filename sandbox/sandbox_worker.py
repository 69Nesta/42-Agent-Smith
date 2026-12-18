import os
import signal
import sys
import traceback
from ast import Module
from contextlib import redirect_stderr, redirect_stdout
from multiprocessing.connection import Connection
from multiprocessing.context import SpawnProcess
from pathlib import Path
from types import CodeType, FrameType

from sandbox.sandbox_ast import SandboxAstValidator
from shared.errors import SandboxSecurityError

from .errors import NamespaceErrors, WorkerErrors
from .sandbox_config import SandboxConfig
from .sandbox_namespace import Namespace
from .utils import PipeStream, memory_limit, send_through_conn

# Frames from these folders are our own code, never shown to the LLM.
_INTERNAL_DIRS: tuple[str, ...] = (
    str(Path(__file__).resolve().parent) + os.sep,  # sandbox/
    str(Path(__file__).resolve().parent.parent / "shared") + os.sep,  # shared/
)


class SandboxWorker(SpawnProcess):
    conn: Connection
    config: SandboxConfig
    ns: Namespace
    _running: bool

    def __init__(self, conn: Connection, config: SandboxConfig) -> None:
        super().__init__(daemon=True)

        self.conn = conn
        self.config = config

    def run(self) -> None:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGUSR1, self._handle_interrupt)

        self._running = False
        self.ns = Namespace(self.config)
        self.conn.send({"type": "ready"})

        while True:
            msg = self.conn.recv()
            match msg["type"]:
                case "shutdown":
                    return
                case "exec":
                    code: str | None = msg.get("code")
                    filename: str | None = msg.get("filename")
                    self._run_one(code or "", filename or "<sandbox>")
                case "reset_ns":
                    self.ns.fresh_ns()

    def _run_one(self, code: str, filename: str) -> None:
        stdout: PipeStream = PipeStream(self.conn, "stdout")
        stderr: PipeStream = PipeStream(self.conn, "stderr")

        error: str | None = None
        final_answer: str | None = None

        signal.signal(signal.SIGALRM, self._handle_timeout)
        interrupted: bool = False
        try:
            tree: Module = SandboxAstValidator.validate(code, filename)
            compiled_code: CodeType = compile(tree, filename, "exec")
            with (
                memory_limit(self.config.max_memory_mb),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                signal.alarm(self.config.max_execution_time_seconds)
                self._running = True
                exec(compiled_code, self.ns.get())
        except KeyboardInterrupt:
            interrupted = True
            error = "KeyboardInterrupt: execution was interrupted by the user.\n"
        except SyntaxError as e:
            error = "".join(traceback.format_exception_only(type(e), e))
        except SandboxSecurityError as e:
            error = WorkerErrors.security_error(e)
        except TimeoutError:
            error = WorkerErrors.soft_timeout(
                self.config.max_execution_time_seconds, stdout.has_output
            )
        except MemoryError:
            error = WorkerErrors.memory_exceeded(self.config.max_memory_mb)
        except ModuleNotFoundError as e:
            error = NamespaceErrors.module_not_found(e)
        except ImportError as e:
            error = NamespaceErrors.import_error(e)
        except Exception:
            error = self._format_error(filename)
        finally:
            self._running = False
            signal.alarm(0)
            stdout.flush()
            stderr.flush()

        send_through_conn(
            self.conn,
            {
                "type": "done",
                "error": error,
                "final_answer": final_answer,
                "interrupted": interrupted,
            },
        )

    def _handle_timeout(self, _signum: int, _frame: FrameType | None) -> None:
        raise TimeoutError(
            "Execution timed out after "
            f"{self.config.max_execution_time_seconds} seconds."
        )

    def _handle_interrupt(self, _signum: int, _frame: FrameType | None) -> None:
        if self._running:
            raise KeyboardInterrupt

    @staticmethod
    def _format_error(filename: str) -> str:
        """Format the current exception, without the sandbox's own frames."""
        etype, exc, tb = sys.exc_info()
        frames = [
            frame
            for frame in traceback.extract_tb(tb)
            if not frame.filename.startswith(_INTERNAL_DIRS)
        ]
        lines: list[str] = []
        if frames:
            lines.append("Traceback (most recent call last):\n")
            lines.extend(traceback.format_list(frames))
        lines.extend(traceback.format_exception_only(etype, exc))
        return "".join(lines)
