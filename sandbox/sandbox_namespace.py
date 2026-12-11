import builtins
from collections.abc import Callable, Mapping, Sequence
from fnmatch import fnmatch
from types import ModuleType
from typing import Any

from .safe_builtins import SAFE_BUILTINS
from .sandbox_config import SandboxConfig


class Namespace:
    ns: dict[str, Any]
    config: SandboxConfig
    functions: dict[str, Callable]

    def __init__(
        self, config: SandboxConfig, functions: dict[str, Callable] | None = None
    ) -> None:
        self.config = config
        self.functions = functions or {}
        self.fresh_ns()

    def get(self) -> dict[str, Any]:
        return self.ns

    def fresh_ns(self) -> dict[str, Any]:
        self.ns = self._build_ns()
        return self.ns

    def add_function(self, name: str, func: Callable) -> None:
        self.functions.update({name: func})

    def _build_builtins(self) -> dict[str, Any]:
        _builtins: dict[str, Any] = {
            name: getattr(builtins, name) for name in SAFE_BUILTINS
        }

        _builtins.update({"__import__": self._safe_import})
        _builtins.update({name: func for name, func in self.functions.items()})
        return _builtins

    def _build_ns(self) -> dict[str, Any]:
        return {
            "__builtins__": self._build_builtins(),
            "__name__": "__main__",
        }

    def _safe_import(
        self,
        name: str,
        globals: Mapping[str, object] | None = None,
        locals: Mapping[str, object] | None = None,
        fromlist: Sequence[str] | None = (),
        level: int = 0,
    ) -> ModuleType:
        if level != 0:
            raise ImportError(
                f"Relative imports are not allowed (attempted to import '{name}').",
                name=name,
            )

        is_allowed: bool = any(
            fnmatch(name, pattern) for pattern in self.config.authorized_imports
        )
        if not is_allowed:
            raise ImportError(
                f"Import of module '{name}' is not allowed in this environment.",
                name=name,
            )
        return __import__(
            name, globals=globals, locals=locals, fromlist=fromlist, level=level
        )
