"""Behavior tests for the worker process: namespace, errors, limits, Ctrl+C."""

import os
import signal
import sys
import threading

import pytest

from sandbox.sandbox_core import SandboxCore
from shared.errors import SandboxInterrupted


def test_print(sandbox: SandboxCore) -> None:
    assert sandbox.execute("print('hello')") == ("hello\n", "")


def test_namespace_persists_between_executions(sandbox: SandboxCore) -> None:
    sandbox.execute("persisted = 41")
    assert sandbox.execute("print(persisted + 1)") == ("42\n", "")


def test_functions_and_classes_persist(sandbox: SandboxCore) -> None:
    sandbox.execute(
        "def fact(n):\n    return 1 if n < 2 else n * fact(n - 1)\nclass A:\n    pass\n"
    )
    assert sandbox.execute("print(fact(5), isinstance(A(), A))")[0] == "120 True\n"


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("1 / 0", "ZeroDivisionError"),
        ("undefined_name", "NameError"),
        ("def f(:", "SyntaxError"),
        ("[][0]", "IndexError"),
    ],
)
def test_errors_are_reported_and_worker_survives(
    sandbox: SandboxCore, code: str, error: str
) -> None:
    out, err = sandbox.execute(code)
    assert error in err
    assert sandbox.execute("print('alive')") == ("alive\n", "")


def test_traceback_hides_sandbox_internals(sandbox: SandboxCore) -> None:
    _, err = sandbox.execute("1 / 0")
    assert "sandbox_worker.py" not in err


def test_traceback_hides_frames_after_sandbox_code(sandbox: SandboxCore) -> None:
    # The module proxy raises from its own file, called by the sandbox code.
    _, err = sandbox.execute("import math\nmath.pi = 3")
    assert "sandbox_proxy_module" not in err
    assert '"<sandbox>", line 2' in err
    assert "AttributeError" in err


def test_traceback_keeps_stdlib_frames(sandbox: SandboxCore) -> None:
    _, err = sandbox.execute("import json\njson.loads('{')")
    assert '"<sandbox>", line 2' in err
    assert "json" in err and "decoder.py" in err
    assert "JSONDecodeError" in err


def test_module_proxy_allows_normal_use(sandbox: SandboxCore) -> None:
    out, err = sandbox.execute(
        "import math, json, re, heapq, itertools, functools, collections.abc\n"
        "from typing import List, Optional\n"
        "from collections import Counter, abc\n"
        "from operator import itemgetter\n"
        "def f(x: List[int]) -> Optional[int]:\n"
        "    return x[0] if x else None\n"
        "print(math.sqrt(16), json.dumps([1]), re.findall(r'\\d', 'a1'))\n"
        "print(heapq.nsmallest(1, [2, 1]), list(itertools.repeat(0, 2)))\n"
        "print(functools.reduce(lambda a, b: a + b, [1, 2]), f([3]))\n"
        "print(isinstance([], collections.abc.Iterable), abc.Sized is not None)\n"
        "print(Counter('aab')['a'], sorted([(1, 'b'), (0, 'a')], key=itemgetter(0)))\n"
    )
    assert err == ""
    assert out == (
        "4.0 [1] ['1']\n[1] [0, 0]\n3 3\nTrue True\n2 [(0, 'a'), (1, 'b')]\n"
    )


def test_soft_timeout_keeps_namespace(fresh_sandbox: SandboxCore) -> None:
    fresh_sandbox.execute("kept = 1")
    pid = fresh_sandbox.worker.pid if fresh_sandbox.worker else None
    _, err = fresh_sandbox.execute("while True:\n    pass")
    assert "TimeoutError" in err
    assert fresh_sandbox.worker is not None and fresh_sandbox.worker.pid == pid
    assert fresh_sandbox.execute("print(kept)") == ("1\n", "")


def test_hard_timeout_kills_and_respawns(fresh_sandbox: SandboxCore) -> None:
    fresh_sandbox.execute("lost = 1")
    pid = fresh_sandbox.worker.pid if fresh_sandbox.worker else None
    # A single long C call: SIGALRM can't interrupt it, so the parent kills.
    out, err = fresh_sandbox.execute("print('before')\nsum(range(10**12))")
    assert "TimeoutError" in err
    assert "before" in out
    assert fresh_sandbox.worker is not None and fresh_sandbox.worker.pid != pid
    assert "NameError" in fresh_sandbox.execute("lost")[1]


def test_output_before_timeout_is_kept(fresh_sandbox: SandboxCore) -> None:
    out, err = fresh_sandbox.execute("print('partial')\nwhile True:\n    pass")
    assert out == "partial\n"
    assert "TimeoutError" in err


def _ctrl_c_after(seconds: float) -> threading.Timer:
    timer = threading.Timer(seconds, lambda: os.kill(os.getpid(), signal.SIGINT))
    timer.start()
    return timer


def test_ctrl_c_interrupts_and_keeps_namespace(fresh_sandbox: SandboxCore) -> None:
    fresh_sandbox.config.max_execution_time_seconds = 10
    fresh_sandbox.execute("kept = 1")
    pid = fresh_sandbox.worker.pid if fresh_sandbox.worker else None
    _ctrl_c_after(0.5)
    with pytest.raises(SandboxInterrupted) as exc:
        fresh_sandbox.execute("print('start')\nwhile True:\n    pass")
    assert exc.value.stdout == "start\n"
    assert "KeyboardInterrupt" in exc.value.stderr
    assert fresh_sandbox.worker is not None and fresh_sandbox.worker.pid == pid
    assert fresh_sandbox.execute("print(kept)") == ("1\n", "")


def test_ctrl_c_in_c_call_respawns(fresh_sandbox: SandboxCore) -> None:
    fresh_sandbox.config.max_execution_time_seconds = 10
    pid = fresh_sandbox.worker.pid if fresh_sandbox.worker else None
    _ctrl_c_after(0.5)
    with pytest.raises(SandboxInterrupted) as exc:
        fresh_sandbox.execute("sum(range(10**12))")
    assert "was killed" in exc.value.stderr
    assert fresh_sandbox.worker is not None and fresh_sandbox.worker.pid != pid


def test_terminal_sigint_does_not_kill_idle_worker(sandbox: SandboxCore) -> None:
    assert sandbox.worker is not None and sandbox.worker.pid is not None
    os.kill(sandbox.worker.pid, signal.SIGINT)
    assert sandbox.execute("print('alive')") == ("alive\n", "")


@pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="RLIMIT_AS is only enforced on Linux"
)
def test_memory_limit(fresh_sandbox: SandboxCore) -> None:
    _, err = fresh_sandbox.execute("a = [0] * 10**9")
    assert "MemoryError" in err or "SandboxCrash" in err
    assert fresh_sandbox.execute("print('alive')") == ("alive\n", "")
