import builtins
from typing import Any

SAFE_BUILTINS: list[str] = [
    # types / conversions
    "bool", "int", "float", "complex", "str", "bytes", "list", "dict",
    "set", "frozenset", "tuple", "object", "type", "slice",
    # iteration / math
    "len", "range", "enumerate", "zip", "map", "filter", "sorted",
    "reversed", "sum", "min", "max", "abs", "round", "pow", "divmod",
    "any", "all", "iter", "next",
    # misc utilities
    "print", "repr", "isinstance", "issubclass", "callable", "hash",
    "dir", "format", "chr", "ord", "bin", "hex", "oct",
    # exceptions
    "BaseException", "Exception", "ValueError", "TypeError", "KeyError",
    "IndexError", "AttributeError", "ZeroDivisionError", "StopIteration",
    "RuntimeError", "NotImplementedError", "AssertionError",
    # needed for `class` statements
    "__build_class__",
]

def build_builtins() -> dict[str, Any]:
    return {name: getattr(builtins, name) for name in SAFE_BUILTINS}
