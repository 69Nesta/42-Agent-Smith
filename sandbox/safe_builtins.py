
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
