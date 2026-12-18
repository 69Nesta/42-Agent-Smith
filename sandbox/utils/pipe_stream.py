from io import TextIOBase
from multiprocessing.connection import Connection

from .send_through_conn import send_through_conn


class PipeStream(TextIOBase):
    """File-like object that forwards writes to the parent over the pipe."""

    def __init__(self, conn: Connection, kind: str, max_chars: int = 20_000) -> None:
        self.conn = conn
        self.kind = kind
        self.max_chars = max_chars
        self.buffer: list[str] = []
        self.sent = 0
        self.has_output = False

    def writable(self) -> bool:
        return True

    def write(self, s: str) -> int:
        if not s:
            return 0
        self.has_output = True
        self.buffer.append(s)
        if "\n" in s or sum(map(len, self.buffer)) > 4096:
            self.flush()
        return len(s)

    def flush(self) -> None:
        if not self.buffer:
            return
        data = "".join(self.buffer)
        self.buffer.clear()
        room = self.max_chars - self.sent
        if room <= 0:
            return
        data = data[:room]
        self.sent += len(data)
        send_through_conn(self.conn, {"type": self.kind, "data": data})
