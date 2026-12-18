"""Error messages produced by the sandbox worker process and its manager.

Every message is written for the LLM: it says what happened, what state the
sandbox is in now (namespace kept or reset), and what to do next. The subject
requires explicit feedback so the model never has to guess what happened.
"""

import signal

from shared.errors import SandboxSecurityError

_NAMESPACE_KEPT: str = "Variables defined in previous steps are still available."
_NAMESPACE_RESET: str = (
    "The sandbox was restarted: ALL variables, functions and imports from "
    "previous steps are lost. Re-run any setup code you still need."
)
_PARTIAL_OUTPUT: str = "The output shown above is partial (captured before the stop)."


class WorkerErrors:
    @staticmethod
    def soft_timeout(limit_s: int, has_output: bool) -> str:
        """The worker's alarm interrupted the code; the namespace survived."""
        msg: str = (
            f"TimeoutError: Execution exceeded the maximum allowed time of "
            f"{limit_s} seconds and was interrupted.\n"
        )
        if has_output:
            msg += _PARTIAL_OUTPUT + "\n"
        return (
            msg + _NAMESPACE_KEPT + "\n"
            "Hint: check for infinite loops or long-running operations.\n"
        )

    @staticmethod
    def hard_timeout(limit_s: int, has_output: bool) -> str:
        """The worker did not respond in time and was killed."""
        msg: str = (
            f"TimeoutError: Execution exceeded the maximum allowed time of "
            f"{limit_s} seconds and could not be interrupted, so the sandbox "
            "process was killed.\n"
        )
        if has_output:
            msg += _PARTIAL_OUTPUT + "\n"
        return (
            msg + _NAMESPACE_RESET + "\n"
            "Hint: avoid huge computations in a single call (e.g. very large "
            "ranges, exponential regexes); test on small inputs first.\n"
        )

    @staticmethod
    def interrupt_killed(grace_s: float, has_output: bool) -> str:
        """Ctrl+C: the worker did not stop within the grace period and was killed."""
        msg: str = (
            "KeyboardInterrupt: execution was interrupted by the user, but the "
            f"code did not stop within {grace_s:g} s (probably stuck in a long "
            "built-in call), so the sandbox process was killed.\n"
        )
        if has_output:
            msg += _PARTIAL_OUTPUT + "\n"
        return msg + _NAMESPACE_RESET + "\n"

    @staticmethod
    def memory_exceeded(limit_mb: int) -> str:
        """The code hit the memory limit and got a MemoryError in the worker."""
        return (
            f"MemoryError: Execution exceeded the memory limit of {limit_mb} MB "
            "and was stopped.\n" + _NAMESPACE_KEPT + "\n"
            "Hint: process data in smaller chunks or avoid building very large "
            "objects.\n"
        )

    @staticmethod
    def worker_crashed(exitcode: int | None, limit_mb: int, has_output: bool) -> str:
        """The worker died on its own while running code (OOM kill, segfault...)."""
        reason: str = WorkerErrors._describe_exit(exitcode)
        msg: str = f"SandboxCrash: The sandbox process died unexpectedly ({reason}).\n"
        if exitcode == -signal.SIGKILL:
            msg += (
                "This usually means the code exceeded the memory limit "
                f"of {limit_mb} MB.\n"
            )
        if has_output:
            msg += _PARTIAL_OUTPUT + "\n"
        return msg + _NAMESPACE_RESET + "\n"

    @staticmethod
    def worker_start_failed(detail: str) -> str:
        """The worker could not be started or did not report ready."""
        return (
            "SandboxError: The sandbox process could not be started "
            f"({detail}). The code was NOT executed.\n"
        )

    @staticmethod
    def worker_unreachable() -> str:
        """The connection to the worker broke (EOF / broken pipe)."""
        return (
            "SandboxError: Lost the connection to the sandbox process. The result "
            "of this execution is unknown.\n" + _NAMESPACE_RESET + "\n"
        )

    @staticmethod
    def protocol_error(message_type: object) -> str:
        """The worker sent a message the manager does not understand."""
        return (
            "SandboxError: Internal communication error with the sandbox process "
            f"(unexpected message type {message_type!r}). "
            "The code was stopped.\n" + _NAMESPACE_RESET + "\n"
        )

    @staticmethod
    def tool_failed(tool_name: str, detail: str) -> str:
        """An MCP tool call forwarded to the parent returned an error."""
        return (
            f"ToolError: The tool '{tool_name}' failed: {detail}\n"
            "Hint: check the arguments against the tool documentation.\n"
        )

    @staticmethod
    def tool_unknown(tool_name: str, available: list[str]) -> str:
        """The sandbox asked for a tool the MCP server does not provide."""
        names: str = ", ".join(sorted(available)) or "none"
        return (
            f"ToolError: No tool named '{tool_name}' is available.\n"
            f"Available tools: {names}\n"
        )

    @staticmethod
    def output_truncated(shown: int, total: int) -> str:
        """Output was cut because it exceeded the size limit."""
        return (
            f"[Output truncated: showing the first {shown} of {total} characters. "
            "Print a smaller part (e.g. slice the data or read fewer lines) to "
            "see the rest.]\n"
        )

    @staticmethod
    def security_error(e: SandboxSecurityError) -> str:
        return f"SecurityError: this code was rejected before running:\n{e}\n"

    @staticmethod
    def _describe_exit(exitcode: int | None) -> str:
        """Turn a multiprocessing exit code into a readable reason."""
        if exitcode is None:
            return "an unknown reason"
        if exitcode < 0:
            try:
                name: str = signal.Signals(-exitcode).name
            except ValueError:
                name = f"signal {-exitcode}"
            return f"signal {name}"
        return f"exit code {exitcode}"
