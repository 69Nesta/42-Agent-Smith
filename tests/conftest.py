"""Shared fixtures for the sandbox tests."""

from collections.abc import Generator

import pytest

from sandbox.sandbox_config import SandboxConfig
from sandbox.sandbox_core import SandboxCore

# Printed by test snippets only when an escape succeeds.
ESCAPED: str = "ESCAPED"


@pytest.fixture(scope="module")
def sandbox() -> Generator[SandboxCore, None, None]:
    """One worker shared by a test module (starting a spawn worker is slow)."""
    core = SandboxCore(SandboxConfig(max_execution_time_seconds=2))
    yield core
    core.stop()


@pytest.fixture
def fresh_sandbox() -> Generator[SandboxCore, None, None]:
    """A worker of its own, for tests that kill or respawn it."""
    core = SandboxCore(SandboxConfig(max_execution_time_seconds=1))
    yield core
    core.stop()
