from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Footer, Input, LoadingIndicator, Static

from agents import AgentApp
from agents.agent import Agent

from .screens import NewAgentScreen
from .widgets import AgentMessage, AgentPanel, ErrorMessage, InfoMessage, UserMessage


class Cli(App[None]):
    TITLE = "Agent Smith"
    CSS_PATH = "styles/cli.tcss"
    BINDINGS = [
        ("ctrl+n", "new_agent", "New agent"),
        ("ctrl+l", "clear", "Clear"),
        ("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.agent_app = AgentApp()

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield AgentPanel(self.agent_app.agent_manager)
            with Vertical(id="main"):
                with VerticalScroll(id="chat"):
                    yield Static(
                        "[b]Agent Smith[/b]\n"
                        "/clear to reset the conversation, /quit to exit",
                        id="welcome",
                    )
                yield Input(placeholder="❯ Ask anything…", id="prompt")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#prompt", Input).focus()
        self._update_subtitle()

    def _update_subtitle(self) -> None:
        agent = self.agent_app.agent_manager.actual_agent
        self.sub_title = agent.model if agent else "no agent"
        self.query_one("#prompt", Input).border_title = self.sub_title

    async def _set_agent(self, agent: Agent) -> None:
        """Make `agent` the active one; the history is kept."""
        manager = self.agent_app.agent_manager
        if agent not in manager.agents:
            manager.add_agent(agent)
        if manager.actual_agent is agent:
            return
        manager.actual_agent = agent
        self.query_one(AgentPanel).refresh_agents()
        self._update_subtitle()
        chat = self.query_one("#chat", VerticalScroll)
        await chat.mount(InfoMessage(f"→ now talking to {agent.model}", markup=False))
        chat.scroll_end(animate=False)

    async def on_agent_panel_agent_selected(
        self, event: AgentPanel.AgentSelected
    ) -> None:
        await self._set_agent(event.agent)
        self.query_one("#prompt", Input).focus()

    def on_agent_panel_new_agent_requested(self) -> None:
        self.action_new_agent()

    def action_new_agent(self) -> None:
        providers = self.agent_app.provider_manager.providers

        async def created(agent: Agent | None) -> None:
            if agent is not None:
                await self._set_agent(agent)
            self.query_one("#prompt", Input).focus()

        self.push_screen(NewAgentScreen(providers), created)

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "prompt":
            return
        text = event.value.strip()
        event.input.clear()
        if not text:
            return
        if text == "/quit":
            self.exit()
            return
        if text == "/clear":
            self.action_clear()
            return

        chat = self.query_one("#chat", VerticalScroll)
        await chat.mount(UserMessage(text, markup=False))
        await chat.mount(LoadingIndicator())
        chat.scroll_end(animate=False)
        event.input.disabled = True
        self.ask(text)

    @work(thread=True, exclusive=True)
    def ask(self, question: str) -> None:
        try:
            answer = self.agent_app.call(question)
            widget: Static | AgentMessage = AgentMessage(answer)
        except Exception as e:  # noqa: BLE001
            widget = ErrorMessage(f"{type(e).__name__}: {e}", markup=False)
        self.call_from_thread(self._show, widget)

    async def _show(self, widget: Static | AgentMessage) -> None:
        chat = self.query_one("#chat", VerticalScroll)
        await chat.query(LoadingIndicator).remove()
        await chat.mount(widget)
        chat.scroll_end(animate=False)
        prompt = self.query_one("#prompt", Input)
        prompt.disabled = False
        prompt.focus()

    def action_clear(self) -> None:
        self.agent_app.clear_history()
        chat = self.query_one("#chat", VerticalScroll)
        chat.query("UserMessage, AgentMessage, ErrorMessage, InfoMessage").remove()
