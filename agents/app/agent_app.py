from typing import cast

import dspy

from agents.agent import Agent
from agents.app.agent_manager import AgentManager
from agents.app.provider_manager import ProviderManager
from agents.errors import AgentError


class AgentApp:
    provider_manager: ProviderManager
    agent_manager: AgentManager

    def __init__(
        self,
        providers_config: str = "agents/default_providers_config.json",
        agents_config: str = "agents/default_agents_config.json",
    ) -> None:
        self.provider_manager = ProviderManager.from_file(providers_config)
        self.agent_manager = AgentManager.from_file(
            agents_config, self.provider_manager
        )

    def call(self, question: str) -> dspy.Prediction:
        if self._is_operational():
            return cast(Agent, self.agent_manager.actual_agent).call(question)

    def _is_operational(self) -> bool:
        if self.agent_manager.actual_agent:
            return True
        raise AgentError("No agent configuredf")

    def run(self) -> None: ...
