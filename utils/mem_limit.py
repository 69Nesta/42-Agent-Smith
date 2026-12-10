"""Cap how much memory sandboxed code may allocate.

Uses RLIMIT_AS (address space), which only Linux enforces. On other platforms
(macOS rejects or ignores RLIMIT_AS, Windows has no `resource`) the limit is a
no-op: check `MEMORY_LIMIT_SUPPORTED` to know whether it is applied.
"""

import os
import sys
from collections.abc import Generator
from contextlib import contextmanager

try:
    import resource
except ImportError:  # Windows
    resource = None  # type: ignore[assignment]

_MIB: int = 1024 * 1024
_STATM: str = "/proc/self/statm"

MEMORY_LIMIT_SUPPORTED: bool = (
    resource is not None and sys.platform.startswith("linux") and os.path.exists(_STATM)
)


def current_address_space() -> int:
    """Virtual memory size of this process, in bytes (Linux only)."""
    with open(_STATM) as statm:
        pages = int(statm.read().split(maxsplit=1)[0])
    return pages * os.sysconf("SC_PAGE_SIZE")


@contextmanager
def memory_limit(max_memory_mb: int | None) -> Generator[None, None, None]:
    """Let the block grow the process by at most `max_memory_mb` MiB.

    The limit is relative to what the process already uses, so the interpreter
    and loaded modules don't eat into the budget. Allocations past it raise
    MemoryError inside the block; the previous limit is restored on exit.
    An existing stricter limit is never loosened.

    Does nothing if `max_memory_mb` is None or <= 0, or on unsupported platforms.
    """
    if (
        resource is None
        or not MEMORY_LIMIT_SUPPORTED
        or not max_memory_mb
        or max_memory_mb <= 0
    ):
        yield
        return

    previous = resource.getrlimit(resource.RLIMIT_AS)
    soft, hard = previous

    limit = current_address_space() + max_memory_mb * _MIB
    for bound in (soft, hard):
        if bound != resource.RLIM_INFINITY:
            limit = min(limit, bound)

    resource.setrlimit(resource.RLIMIT_AS, (limit, hard))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_AS, previous)
