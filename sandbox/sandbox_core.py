import os
import signal
import time
import traceback
from io import StringIO
from multiprocessing import Pipe
from multiprocessing.connection import Connection
from typing import ClassVar

from shared.errors import SandboxInterrupted, SandboxWorkerError

from .errors import WorkerErrors
from .sandbox_config import SandboxConfig
from .sandbox_worker import SandboxWorker


class SandboxCore:
    READY_TIMEOUT_S: ClassVar[float] = 2.0
    INTERRUPT_GRACE_S: ClassVar[float] = 1.0
    FILENAME: ClassVar[str] = "<sandbox>"
    config: SandboxConfig
    conn: Connection | None
    worker: SandboxWorker | None

    def __init__(
        self, config: SandboxConfig | None = None, auto_start: bool = True
    ) -> None:
        self.config = config or SandboxConfig()
        self.conn = None
        self.worker = None

        if auto_start:
            self.start()

    def start(self) -> None:
        if self.worker is not None or self.conn is not None:
            raise SandboxWorkerError("Sandbox worker already started")
        parent_conn, worker_conn = Pipe(duplex=True)
        self.worker = SandboxWorker(worker_conn, self.config)

        try:
            self.worker.start()
        except OSError as e:
            raise SandboxWorkerError(WorkerErrors.worker_start_failed(str(e))) from e
        finally:
            worker_conn.close()

        self.conn = parent_conn
        try:
            if not parent_conn.poll(self.READY_TIMEOUT_S):
                self._kill()
                raise SandboxWorkerError(
                    WorkerErrors.worker_start_failed(
                        f"no answer within {self.READY_TIMEOUT_S:.0f} s"
                    )
                )
            msg = parent_conn.recv()
        except (EOFError, OSError) as e:
            exitcode: int | None = self.worker.exitcode
            self._kill()
            raise SandboxWorkerError(
                WorkerErrors.worker_start_failed(
                    f"worker exited during startup (exit code {exitcode})"
                )
            ) from e
        if msg.get("type") != "ready":
            self._kill()
            raise SandboxWorkerError(
                WorkerErrors.worker_start_failed(f"unexpected message {msg!r}")
            )

    def get_connection(self) -> Connection:
        if self.conn is None or self.worker is None:
            raise SandboxWorkerError("Worker not started!")

        return self.conn

    def refresh_ns(self) -> None:
        self.get_connection().send({"type": "reset_ns"})

    def execute(self, code: str, filename: str = FILENAME) -> tuple[str, str]:
        stdout: StringIO = StringIO()
        stderr: StringIO = StringIO()

        try:
            compile(code, filename, "exec")
        except SyntaxError as e:
            return "", "".join(traceback.format_exception_only(type(e), e))

        limit: int = self.config.max_execution_time_seconds
        conn: Connection = self.get_connection()

        conn.send({"type": "exec", "code": code, "filename": filename})
        deadline: float = time.monotonic() + limit + 1.0
        # interrupted: bool = False

        while True:
            try:
                left = deadline - time.monotonic()
                if left <= 0 or not conn.poll(left):
                    self._kill_and_respawn()
                    stderr.write(
                        WorkerErrors.hard_timeout(limit, bool(stdout.getvalue()))
                    )
                    break
                msg = conn.recv()
                match msg.get("type"):
                    case "stdout":
                        stdout.write(msg.get("data"))
                    case "stderr":
                        stderr.write(msg.get("data"))
                    case "done":
                        if msg["error"]:
                            stderr.write(msg.get("error"))
                        break
                    case other:
                        self._kill_and_respawn()
                        stderr.write(WorkerErrors.protocol_error(other))
                        break
            except KeyboardInterrupt as e:
                self._interrupt_worker(stdout, stderr)
                raise SandboxInterrupted(stdout.getvalue(), stderr.getvalue()) from e

        return stdout.getvalue(), stderr.getvalue()

    def _kill(self) -> None:
        if self.worker is not None and self.worker.is_alive():
            self.worker.kill()
        if self.worker is not None:
            self.worker.join(1)
        if self.conn is not None:
            self.conn.close()
        self.conn = None
        self.worker = None

    def _kill_and_respawn(self) -> None:
        self._kill()
        self.start()

    def _interrupt_worker(self, stdout: StringIO, stderr: StringIO) -> None:
        """Ask the worker to stop the running code; kill it if it doesn't."""
        if self.worker is None or self.worker.pid is None or self.conn is None:
            return
        os.kill(self.worker.pid, signal.SIGUSR1)

        deadline = time.monotonic() + self.INTERRUPT_GRACE_S
        try:
            while (left := deadline - time.monotonic()) > 0 and self.conn.poll(left):
                msg = self.conn.recv()
                if msg["type"] in ("stdout", "stderr"):
                    (stdout if msg["type"] == "stdout" else stderr).write(msg["data"])
                elif msg["type"] == "done":
                    stderr.write(msg["error"] or "")
                    return
        except (EOFError, OSError):
            pass
        self._kill_and_respawn()
        stderr.write(
            WorkerErrors.interrupt_killed(
                self.INTERRUPT_GRACE_S, bool(stdout.getvalue() or stderr.getvalue())
            )
        )

    def stop(self) -> None:
        if self.conn is not None and self.worker is not None and self.worker.is_alive():
            try:
                self.conn.send({"type": "shutdown"})
            except (BrokenPipeError, OSError):
                pass
            self.worker.join(1)
        self._kill()
