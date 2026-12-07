import dspy

from agents.app.agent_manager import AgentManager
from agents.app.provider_manager import ProviderManager


class App:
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

    def ask(self, question: str) -> dspy.Prediction:
        agent = self.agent_manager.actual_agent
        if agent is None:
            raise RuntimeError("No agent configured")
        return agent.call(question)

    def run(self) -> None:
        ...
