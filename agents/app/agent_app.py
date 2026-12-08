from pathlib import Path
from typing import cast

from sandbox import Sandbox
from utils import Utils

from ..agent import Agent
from ..errors import AgentError
from ..utils.models import HistoryEntry
from .agent_manager import AgentManager
from .provider_manager import ProviderManager

_PKG_DIR = Path(__file__).resolve().parent.parent


class AgentApp:
    provider_manager: ProviderManager
    agent_manager: AgentManager
    history: list[HistoryEntry]
    sandbox: Sandbox

    def __init__(
        self,
        providers_config: str | Path = _PKG_DIR / "default_providers_config.json",
        agents_config: str | Path = _PKG_DIR / "default_agents_config.json",
    ) -> None:
        self.provider_manager = ProviderManager.from_file(providers_config)
        self.agent_manager = AgentManager.from_file(
            agents_config, self.provider_manager
        )
        self.history = []
        self.sandbox = Sandbox()

    def clear_history(self) -> None:
        self.history = []

    def _format_history(self) -> str:
        return "\n".join(f"[{e.author}] {e.content}" for e in self.history)

    def call(self, question: str) -> str:
        self._check_operational()
        agent = cast(Agent, self.agent_manager.actual_agent)

        result = agent.call(question, self._format_history())

        self.history.append(HistoryEntry("user", question))

        codes = [
            c for c in Utils.extract_code(result.response) if c.language == "python"
        ]

        response = Utils.format_output(
            result.response, [(c, self.sandbox.execute(c.content)) for c in codes]
        )

        self.history.append(HistoryEntry(agent.model, response))
        return response

    def _check_operational(self) -> None:
        if self.agent_manager.actual_agent is None:
            raise AgentError("No agent configuredf")
