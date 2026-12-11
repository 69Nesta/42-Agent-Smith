from collections.abc import Callable

from .sandbox_config import SandboxConfig
from .sandbox_interactive import SandboxInteractive


class SandboxAnswer(SandboxInteractive):
    def __init__(
        self,
        config: SandboxConfig | None = None,
        callback_final_answer: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(config)

        if callback_final_answer:
            self.namespace.add_function("final_answer", callback_final_answer)
            self.namespace.fresh_ns()
