from collections.abc import Callable
from types import ModuleType
from typing import Any

# Public attributes that still lead out of the sandbox:
# - attrgetter/methodcaller turn a string into attribute access, which the
#   AST check can't see ("__class__" is just a string to it);
# - Formatter.get_field walks "0.__class__" and returns the object;
# - get_type_hints/ForwardRef evaluate string annotations with eval().
BLOCKED_MODULE_ATTRS: dict[str, frozenset[str]] = {
    "operator": frozenset({"attrgetter", "methodcaller"}),
    "string": frozenset({"Formatter"}),
    "typing": frozenset({"get_type_hints", "ForwardRef"}),
}


class SandboxProxyModule:
    """Expose a module's public attributes, but no other module and no setter.

    Attributes that are themselves modules (json.codecs, typing.sys) are only
    returned if that module is in the import allowlist, and wrapped again.
    """

    __slots__ = ("_module", "_is_allowed")

    def __init__(self, module: ModuleType, is_allowed: Callable[[str], bool]) -> None:
        object.__setattr__(self, "_module", module)
        object.__setattr__(self, "_is_allowed", is_allowed)

    def __getattr__(self, name: str) -> Any:
        module: ModuleType = object.__getattribute__(self, "_module")
        is_allowed: Callable[[str], bool] = object.__getattribute__(self, "_is_allowed")
        if name.startswith("_"):
            raise AttributeError(
                f"module '{module.__name__}' has no attribute '{name}'"
            )
        if name in BLOCKED_MODULE_ATTRS.get(module.__name__, frozenset()):
            raise AttributeError(
                f"'{module.__name__}.{name}' is not allowed in this environment"
            )

        value = getattr(module, name)
        if isinstance(value, ModuleType):
            if not is_allowed(value.__name__):
                raise AttributeError(
                    f"module '{value.__name__}' (reached through "
                    f"'{module.__name__}.{name}') is not allowed in this environment"
                )
            return SandboxProxyModule(value, is_allowed)
        return value

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("modules are read-only in this environment")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("modules are read-only in this environment")

    def __dir__(self) -> list[str]:
        module: ModuleType = object.__getattribute__(self, "_module")
        blocked = BLOCKED_MODULE_ATTRS.get(module.__name__, frozenset())
        return [n for n in dir(module) if not n.startswith("_") and n not in blocked]

    def __repr__(self) -> str:
        module: ModuleType = object.__getattribute__(self, "_module")
        return f"<module '{module.__name__}' (sandboxed)>"
