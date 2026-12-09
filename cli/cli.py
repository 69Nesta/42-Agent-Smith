from textual import work
from textual.app import App, ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Footer, Input, LoadingIndicator, Static

from agents import AgentApp

from .widgets import AgentMessage, ErrorMessage, UserMessage


class Cli(App[None]):
    TITLE = "Agent Smith"
    CSS_PATH = "styles/cli.tcss"
    BINDINGS = [
        ("ctrl+l", "clear", "Clear"),
        ("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.agent_app = AgentApp()

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="chat"):
            agent = self.agent_app.agent_manager.actual_agent
            model = agent.model if agent else "no agent"
            yield Static(
                f"[b]Agent Smith[/b] · {model}\n"
                "/clear to reset the conversation, /quit to exit",
                id="welcome",
            )
        yield Input(placeholder="❯ Ask anything…", id="prompt")
        yield Footer()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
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
        chat.query("UserMessage, AgentMessage, ErrorMessage").remove()
