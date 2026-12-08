from dotenv import load_dotenv

from .app.agent_app import AgentApp
from .app.agent_manager import AgentManager
from .errors import AgentError, ApiKeyError, ProviderError
from .utils.models import HistoryEntry, Provider


def test_load_app() -> AgentApp:
    app = AgentApp()
    assert app.provider_manager.providers, "no provider loaded"
    assert app.agent_manager.actual_agent is not None, "no agent loaded"
    print(f"[OK] app loaded: {app.agent_manager.actual_agent.model}")
    return app


def test_unknown_provider() -> None:
    try:
        Provider(provider_name="not_a_provider", api_key="OPENROUTER_API_KEY")
    except ProviderError as e:
        print(f"[OK] unknown provider rejected: {e}")
        return
    raise AssertionError("unknown provider accepted")


def test_missing_api_key() -> None:
    try:
        Provider(provider_name="openrouter", api_key="DOES_NOT_EXIST_KEY")
    except ApiKeyError as e:
        print(f"[OK] missing api key rejected: {e}")
        return
    raise AssertionError("missing api key accepted")


def test_no_agent(app: AgentApp) -> None:
    empty = AgentApp.__new__(AgentApp)
    empty.provider_manager = app.provider_manager
    empty.agent_manager = AgentManager()
    empty.history = []
    try:
        empty.call("hello")
    except AgentError as e:
        print(f"[OK] call without agent rejected: {e}")
        return
    raise AssertionError("call without agent accepted")


def test_agent_manager(app: AgentApp) -> None:
    manager = AgentManager()
    agent = app.agent_manager.agents[0]
    manager.add_agent(agent)
    assert manager.actual_agent is agent
    manager.remove_agent(agent)
    assert manager.actual_agent is None and manager.agents == []
    print("[OK] agent manager add/remove")


def test_history(app: AgentApp) -> None:
    app.history = [HistoryEntry("user", "hi"), HistoryEntry("bot", "hello")]
    assert app._format_history() == "[user] hi\n[bot] hello"
    app.clear_history()
    assert app.history == []
    print("[OK] history format/clear")


def test_call(app: AgentApp) -> None:
    result = app.call("Say only the word 'pong'.")
    print(f"[OK] call response: {result!r}")
    result = app.call("What did I ask you just before?")
    print(f"[OK] call with history: {result!r}")
    assert len(app.history) == 4


def test_sandbox_link(app: AgentApp) -> None:
    app.clear_history()
    result = app.call(
        "Write a short Python script that prints check if a word is a palindrome"
    )
    print(f"[OK] sandbox call response: {result}")
    assert "Sandbox execution output:" in result, "python code not sent to sandbox"
    print("[OK] python code routed to sandbox")


if __name__ == "__main__":
    load_dotenv()

    app = test_load_app()
    test_unknown_provider()
    test_missing_api_key()
    test_no_agent(app)
    test_agent_manager(app)
    test_history(app)
    test_call(app)
    test_sandbox_link(app)
