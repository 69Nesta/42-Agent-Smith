from typing import ClassVar


class IndentUtils:
    INDENT: ClassVar[str] = " " * 4
    DEDENT_AFTER: ClassVar[tuple[str, ...]] = (
        "return",
        "pass",
        "break",
        "continue",
        "raise",
    )
    CLAUSE_OPENERS: ClassVar[dict[str, tuple[str, ...]]] = {
        "elif": ("if", "elif"),
        "else": ("if", "elif", "for", "while", "try", "except"),
        "except": ("try", "except"),
        "finally": ("try", "except", "else"),
        "case": ("match",),
    }

    @staticmethod
    def indent_of(line: str) -> str:
        return line[: len(line) - len(line.lstrip())]

    @staticmethod
    def first_word(line: str) -> str:
        return line.strip().split(maxsplit=1)[0].rstrip(":") if line.strip() else ""

    @staticmethod
    def next_indent(lines: list[str]) -> str:
        """Guess the indentation of the line following `lines`."""
        last = lines[-1]
        indent = IndentUtils.indent_of(last)
        code = last.split("#", 1)[0].rstrip()
        if code.endswith(":"):
            return indent + IndentUtils.INDENT
        if IndentUtils.first_word(last) in IndentUtils.DEDENT_AFTER:
            return indent[: -len(IndentUtils.INDENT)]
        return indent

    @staticmethod
    def clause_indent(lines: list[str], indent: str, clause: str) -> str:
        """Indent for an `else`/`except`/...: align it with the latest header it
        can continue, at or left of the current indent."""
        limit = len(indent)
        for prev in reversed(lines):
            header = IndentUtils.indent_of(prev)
            if len(header) > limit or not prev.strip():
                continue
            limit = len(header)
            if IndentUtils.first_word(prev) in IndentUtils.CLAUSE_OPENERS[clause]:
                return header if clause != "case" else header + IndentUtils.INDENT
        return indent[: -len(IndentUtils.INDENT)]
