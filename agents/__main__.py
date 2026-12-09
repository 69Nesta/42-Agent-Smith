from dotenv import load_dotenv

from utils import Logger, LogLevel

from .app.agent_app import AgentApp
from .app.agent_manager import AgentManager
from .errors import AgentError, ApiKeyError, ProviderError
from .utils.models import HistoryEntry, Provider


def test_load_app() -> AgentApp:
    app = AgentApp()
    assert app.provider_manager.providers, "no provider loaded"
    assert app.agent_manager.actual_agent is not None, "no agent loaded"
    Logger.log(f"app loaded: {app.agent_manager.actual_agent.model}")
    return app


def test_unknown_provider() -> None:
    try:
        Provider(provider_name="not_a_provider", api_key="OPENROUTER_API_KEY")
    except ProviderError as e:
        Logger.log(f"unknown provider rejected: {e}")
        return
    raise AssertionError("unknown provider accepted")


def test_missing_api_key() -> None:
    try:
        Provider(provider_name="openrouter", api_key="DOES_NOT_EXIST_KEY")
    except ApiKeyError as e:
        Logger.log(f"missing api key rejected: {e}")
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
        Logger.log(f"call without agent rejected: {e}")
        return
    raise AssertionError("call without agent accepted")


def test_agent_manager(app: AgentApp) -> None:
    manager = AgentManager()
    agent = app.agent_manager.agents[0]
    manager.add_agent(agent)
    assert manager.actual_agent is agent
    manager.remove_agent(agent)
    assert manager.actual_agent is None and manager.agents == []
    Logger.log("agent manager add/remove")


def test_history(app: AgentApp) -> None:
    app.history = [HistoryEntry("user", "hi"), HistoryEntry("bot", "hello")]
    assert app._format_history() == "[user] hi\n[bot] hello"
    app.clear_history()
    assert app.history == []
    Logger.log("history format/clear")


def test_call(app: AgentApp) -> None:
    result = app.call("Say only the word 'pong'.")
    Logger.log(f"call response: {result!r}")
    result = app.call("What did I ask you just before?")
    Logger.log(f"call with history: {result!r}")
    assert len(app.history) == 4


def test_sandbox_link(app: AgentApp) -> None:
    app.clear_history()
    result = app.call(
        "Write a short Python script that prints check if a word is a palindrome."
        "Write test withtout input function"
    )
    Logger.log(f"sandbox call response: {result}")
    assert "Sandbox execution output:" in result, "python code not sent to sandbox"
    Logger.log("python code routed to sandbox")


if __name__ == "__main__":
    load_dotenv()

    app = test_load_app()
    tests = [
        test_unknown_provider,
        test_missing_api_key,
        lambda: test_no_agent(app),
        lambda: test_agent_manager(app),
        lambda: test_history(app),
        lambda: test_call(app),
        lambda: test_sandbox_link(app),
    ]
    failed = 0
    for test in Logger.progress(tests, desc="tests"):
        try:
            test()
        except AssertionError as e:
            failed += 1
            Logger.log(f"test failed: {e}", LogLevel.ERROR)
    if failed:
        Logger.log(f"{failed}/{len(tests)} tests failed", LogLevel.FATAL)
        raise SystemExit(1)
    Logger.log(f"all {len(tests)} tests passed")
