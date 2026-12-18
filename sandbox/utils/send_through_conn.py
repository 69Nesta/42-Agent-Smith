import signal
from multiprocessing.connection import Connection


def send_through_conn(conn: Connection, msg: dict) -> None:
    """Send a message without SIGALRM being able to cut it in half."""
    old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM, signal.SIGUSR1})
    try:
        conn.send(msg)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)
