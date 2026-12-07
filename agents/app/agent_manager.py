from agents.agent import Agent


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
