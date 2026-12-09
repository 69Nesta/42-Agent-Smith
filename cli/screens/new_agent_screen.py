from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, OptionList, Select
from textual.widgets.option_list import Option

from agents.agent import Agent
from agents.utils.models import Provider


class NewAgentScreen(ModalScreen[Agent | None]):
    """Pick a provider and one of its models, returns the new Agent."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, providers: list[Provider]) -> None:
        super().__init__()
        self.providers = {p.provider_name: p for p in providers}

    def compose(self) -> ComposeResult:
        with Vertical(id="new-agent-dialog"):
            yield Label("New agent", classes="panel-title")
            yield Select(
                [(name, name) for name in self.providers],
                allow_blank=False,
                id="provider",
            )
            yield Input(placeholder="Filter models…", id="model-filter")
            yield OptionList(id="models")
            with Horizontal(id="new-agent-buttons"):
                yield Button("Cancel", id="cancel")
                yield Button("Create", id="create", variant="primary")

    def on_mount(self) -> None:
        self._fill_models()
        self.query_one("#model-filter", Input).focus()

    def _provider(self) -> Provider:
        return self.providers[str(self.query_one("#provider", Select).value)]

    def _fill_models(self) -> None:
        text = self.query_one("#model-filter", Input).value.lower()
        options = self.query_one("#models", OptionList)
        options.clear_options()
        options.add_options(
            Option(m, id=m) for m in self._provider().model_list if text in m.lower()
        )
        if options.option_count:
            options.highlighted = 0

    def on_select_changed(self, event: Select.Changed) -> None:
        event.stop()
        self._fill_models()

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self._fill_models()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self._create()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self._create()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        if event.button.id == "create":
            self._create()
        else:
            self.action_cancel()

    def _create(self) -> None:
        options = self.query_one("#models", OptionList)
        if options.highlighted is None:
            self.notify("Pick a model", severity="warning")
            return
        model = options.get_option_at_index(options.highlighted).id
        self.dismiss(Agent(provider=self._provider(), model=str(model)))

    def action_cancel(self) -> None:
        self.dismiss(None)
