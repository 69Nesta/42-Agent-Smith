import builtins
from collections.abc import Mapping, Sequence
from fnmatch import fnmatch
from types import ModuleType
from typing import Any

from .safe_builtins import SAFE_BUILTINS
from .sandbox_config import SandboxConfig
from .sandbox_proxy_module import SandboxProxyModule


class Namespace:
    ns: dict[str, Any]
    config: SandboxConfig

    def __init__(self, config: SandboxConfig) -> None:
        self.config = config
        self.fresh_ns()

    def get(self) -> dict[str, Any]:
        return self.ns

    def fresh_ns(self) -> dict[str, Any]:
        self.ns = self._build_ns()
        return self.ns

    def _build_builtins(self) -> dict[str, Any]:
        _builtins: dict[str, Any] = {
            name: getattr(builtins, name) for name in SAFE_BUILTINS
        }

        _builtins.update({"__import__": self._safe_import})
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
    ) -> SandboxProxyModule:
        if level != 0:
            raise ImportError(
                f"Relative imports are not allowed (attempted to import '{name}').",
                name=name,
            )

        if not self._is_allowed(name):
            raise ImportError(
                f"Import of module '{name}' is not allowed in this environment.",
                name=name,
            )
        module: ModuleType = __import__(
            name, globals=globals, locals=locals, fromlist=fromlist, level=level
        )
        return SandboxProxyModule(module, self._is_allowed)

    def _is_allowed(self, name: str) -> bool:
        return any(fnmatch(name, pattern) for pattern in self.config.authorized_imports)
