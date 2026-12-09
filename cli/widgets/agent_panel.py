from textual.app import ComposeResult
from textual.containers import Vertical
from textual.message import Message
from textual.widgets import Label, Select

from agents.agent import Agent
from agents.app.agent_manager import AgentManager

NEW_AGENT = -1


class AgentPanel(Vertical):
    """Left panel: a select showing the active agent, to switch or create one."""

    class AgentSelected(Message):
        def __init__(self, agent: Agent) -> None:
            super().__init__()
            self.agent = agent

    class NewAgentRequested(Message):
        pass

    def __init__(self, agent_manager: AgentManager) -> None:
        super().__init__()
        self.agent_manager = agent_manager

    def compose(self) -> ComposeResult:
        yield Label("Agent", classes="panel-title")
        yield Select[int](self._options(), allow_blank=False, id="agent-select")

    def on_mount(self) -> None:
        self.refresh_agents()

    def refresh_agents(self) -> None:
        """Rebuild the list and select the active agent."""
        agents = self.agent_manager.agents
        active = self.agent_manager.actual_agent
        select = self.query_one("#agent-select", Select)
        with select.prevent(Select.Changed):
            select.set_options(self._options())
            if active in agents:
                select.value = agents.index(active)

    def _options(self) -> list[tuple[str, int]]:
        agents = [(a.model, i) for i, a in enumerate(self.agent_manager.agents)]
        return [*agents, ("+ New agent…", NEW_AGENT)]

    def on_select_changed(self, event: Select.Changed) -> None:
        event.stop()
        agents = self.agent_manager.agents
        if event.value == NEW_AGENT:
            self.refresh_agents()
            self.post_message(self.NewAgentRequested())
        elif isinstance(event.value, int) and event.value < len(agents):
            agent = agents[event.value]
            if agent is not self.agent_manager.actual_agent:
                self.post_message(self.AgentSelected(agent))
