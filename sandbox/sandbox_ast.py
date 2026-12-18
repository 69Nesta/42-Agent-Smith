import ast
from typing import cast

from shared.errors import SandboxSecurityError

# Frames and tracebacks lead back to the worker's globals; format() can walk
# attributes from inside a string, where the AST can't see them.
BLOCKED_ATTRS: frozenset[str] = frozenset(
    {
        "tb_frame",
        "tb_next",
        "f_back",
        "f_globals",
        "f_locals",
        "f_builtins",
        "f_code",
        "gi_frame",
        "gi_code",
        "cr_frame",
        "cr_code",
        "ag_frame",
        "ag_code",
        "mro",
        "format",
        "format_map",
    }
)
BLOCKED_NAMES: frozenset[str] = frozenset(
    {
        "__builtins__",
        "__import__",
        "__loader__",
        "__spec__",
    }
)


class SandboxAstValidator(ast.NodeVisitor):
    """Collect every forbidden construct in a piece of sandboxed code."""

    def __init__(self) -> None:
        self.errors: list[str] = []

    def _deny(self, node: ast.expr, reason: str) -> None:
        self.errors.append(f"line {node.lineno}: {reason}")

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr.startswith("_"):
            self._deny(
                node, f"access to private attribute '.{node.attr}' is not allowed"
            )
        elif node.attr in BLOCKED_ATTRS:
            self._deny(node, f"access to attribute '.{node.attr}' is not allowed")
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in BLOCKED_NAMES:
            self._deny(node, f"use of '{node.id}' is not allowed")
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name.startswith("_"):
                self._deny(
                    cast(ast.Attribute, node),
                    f"import of private name '{alias.name}' is not allowed",
                )
        self.generic_visit(node)

    @classmethod
    def validate(cls, code: str, filename: str) -> ast.Module:
        """Parse and check `code`. Raises SyntaxError or SandboxSecurityError."""
        tree = ast.parse(code, filename)
        validator = cls()
        validator.visit(tree)
        if validator.errors:
            raise SandboxSecurityError("\n".join(validator.errors))
        return tree
