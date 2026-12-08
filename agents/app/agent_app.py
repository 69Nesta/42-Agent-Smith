from typing import cast

import dspy

from agents.agent import Agent
from agents.app.agent_manager import AgentManager
from agents.app.provider_manager import ProviderManager
from agents.errors import AgentError
from agents.utils.models import HistoryEntry


class AgentApp:
    provider_manager: ProviderManager
    agent_manager: AgentManager
    history: list[HistoryEntry]

    def __init__(
        self,
        providers_config: str = "agents/default_providers_config.json",
        agents_config: str = "agents/default_agents_config.json",
    ) -> None:
        self.provider_manager = ProviderManager.from_file(providers_config)
        self.agent_manager = AgentManager.from_file(
            agents_config, self.provider_manager
        )
        self.history = []

    def clear_history(self) -> None:
        self.history = []

    def _format_history(self) -> str:
        return "\n".join(f"[{e.author}] {e.content}" for e in self.history)

    def call(self, question: str) -> dspy.Prediction:
        self._check_operational()
        agent = cast(Agent, self.agent_manager.actual_agent)

        result = agent.call(question, self._format_history())

        self.history.append(HistoryEntry("user", question))

        # TODO: edit with the result to history after sandbox execution

        self.history.append(HistoryEntry(agent.model, result.response))
        return result

    def _check_operational(self) -> None:
        if self.agent_manager.actual_agent is None:
            raise AgentError("No agent configuredf")
