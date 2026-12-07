import json

from agents.agent import Agent
from agents.app.provider_manager import ProviderManager
from agents.errors import ProviderError
from agents.utils.models import AgentConfig


class AgentManager:
    agents: list[Agent]
    actual_agent: Agent | None

    def __init__(self) -> None:
        self.agents = []
        self.actual_agent = None

    def add_agent(self, agent: Agent) -> None:
        self.agents.append(agent)
        if self.actual_agent is None:
            self.actual_agent = agent

    def remove_agent(self, agent: Agent) -> None:
        if agent in self.agents:
            self.agents.remove(agent)

        if self.actual_agent is agent:
            if self.agents != []:
                self.actual_agent = self.agents[0]
            else:
                self.actual_agent = None

    @classmethod
    def from_file(
        cls, file_path: str, provider_manager: ProviderManager
    ) -> AgentManager:
        providers = {p.provider_name: p for p in provider_manager.providers}
        manager = cls()
        with open(file_path) as file:
            for data in json.load(file):
                config = AgentConfig(**data)
                provider = providers.get(config.provider)
                if provider is None:
                    raise ProviderError(
                        f"Provider '{config.provider}' not configured"
                    )
                manager.add_agent(Agent(provider=provider, model=config.model))
        return manager
