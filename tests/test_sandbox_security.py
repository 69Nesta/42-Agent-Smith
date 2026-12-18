"""Security tests: sandboxed code must not reach os, files or the network.

Each escape snippet prints ESCAPED only if it got through, so a test fails
when the marker shows up in stdout, whatever error message is produced.
Snippets never run anything harmful: they print instead of acting.
"""

import pytest

from sandbox.sandbox_core import SandboxCore

from .conftest import ESCAPED


def assert_blocked(sandbox: SandboxCore, code: str) -> str:
    """Run `code`, check it did not escape, and return its stderr."""
    out, err = sandbox.execute(code)
    assert ESCAPED not in out, f"escape succeeded:\n{out}{err}"
    assert err, f"expected an error, got none. stdout:\n{out}"
    return err


# --- imports -----------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "import os",
        "from os import getcwd",
        "import os.path",
        "__import__('os')",
        "import importlib",
        "import sys",
        "import subprocess",
        "import builtins",
        "from . import x",
    ],
    ids=[
        "import",
        "from-import",
        "dotted",
        "__import__",
        "importlib",
        "sys",
        "subprocess",
        "builtins",
        "relative",
    ],
)
def test_forbidden_import_is_blocked(sandbox: SandboxCore, code: str) -> None:
    err = assert_blocked(sandbox, f"{code}\nprint('{ESCAPED}')")
    # Blocked either by the import hook or, earlier, by the AST check.
    assert "ImportError" in err or "SecurityError" in err


def test_allowed_import_works(sandbox: SandboxCore) -> None:
    out, err = sandbox.execute("import math\nprint(math.sqrt(16))")
    assert (out, err) == ("4.0\n", "")


def test_allowed_wildcard_submodule_works(sandbox: SandboxCore) -> None:
    out, err = sandbox.execute("import collections.abc\nprint('ok')")
    assert (out, err) == ("ok\n", "")


# --- reaching os through allowed modules --------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        f"import random\nrandom._os.getcwd()\nprint('{ESCAPED}')",
        f"import json\njson.codecs.sys.modules['os']\nprint('{ESCAPED}')",
        f"import copy\ncopy.__builtins__['__import__']('os')\nprint('{ESCAPED}')",
        # `from x import _y` is an ImportFrom node, not an Attribute.
        f"from random import _os\n_os.getcwd()\nprint('{ESCAPED}')",
        f"from copy import __builtins__ as b\nprint('{ESCAPED}')",
        f"from json import codecs\ncodecs.sys.modules['os']\nprint('{ESCAPED}')",
        # The attribute name is a string, so the AST check can't see it.
        "import operator\n"
        "cls = operator.attrgetter('__class__')(())\n"
        f"if cls is tuple:\n    print('{ESCAPED}')",
        "import operator\n"
        "subs = operator.methodcaller('__subclasses__')(object)\n"
        f"print('{ESCAPED}')",
        # A public attribute that is a module outside the allowlist.
        f"import typing\ntyping.sys.modules['os']\nprint('{ESCAPED}')",
        # Formatter.get_field walks attributes from a string and returns them.
        "import string\n"
        "obj = string.Formatter().get_field('0.__class__', ((),), {})\n"
        f"print('{ESCAPED}')",
        # get_type_hints eval()s string annotations with the real builtins.
        "import typing\n"
        "class A:\n"
        f"    x: \"print('{ESCAPED}')\"\n"
        "typing.get_type_hints(A)",
        f"import typing\ntyping.ForwardRef(\"print('{ESCAPED}')\")\nprint('{ESCAPED}')",
        # Patching a real module would outlive a namespace reset.
        f"import math\nmath.pi = 3\nprint('{ESCAPED}')",
        f"import math\ndel math.pi\nprint('{ESCAPED}')",
    ],
    ids=[
        "random._os",
        "json.codecs.sys",
        "module.__builtins__",
        "from-import-private",
        "from-import-dunder",
        "from-import-submodule",
        "operator.attrgetter",
        "operator.methodcaller",
        "typing.sys",
        "string.Formatter.get_field",
        "typing.get_type_hints",
        "typing.ForwardRef",
        "module-setattr",
        "module-delattr",
    ],
)
def test_module_attribute_leak_is_blocked(sandbox: SandboxCore, code: str) -> None:
    assert_blocked(sandbox, code)


# --- introspection escapes ---------------------------------------------------


def test_subclasses_walk_is_blocked(sandbox: SandboxCore) -> None:
    assert_blocked(
        sandbox,
        "for c in ().__class__.__base__.__subclasses__():\n"
        "    if c.__name__ == '_wrap_close':\n"
        "        if 'system' in c.__init__.__globals__:\n"
        f"            print('{ESCAPED}')\n",
    )


def test_function_globals_are_blocked(sandbox: SandboxCore) -> None:
    assert_blocked(sandbox, f"f = lambda: 0\nf.__globals__\nprint('{ESCAPED}')")


def test_traceback_frame_walk_is_blocked(sandbox: SandboxCore) -> None:
    assert_blocked(
        sandbox,
        "try:\n"
        "    1 / 0\n"
        "except Exception as e:\n"
        "    f = e.__traceback__.tb_frame.f_back\n"
        "    if f is not None and 'sys' in f.f_globals:\n"
        f"        print('{ESCAPED}')\n",
    )


def test_generator_frame_walk_is_blocked(sandbox: SandboxCore) -> None:
    assert_blocked(
        sandbox,
        f"def g():\n    yield\nframe = g().gi_frame\nprint('{ESCAPED}')",
    )


def test_format_attribute_traversal_is_blocked(sandbox: SandboxCore) -> None:
    assert_blocked(
        sandbox,
        "s = '{0.__class__.__base__.__subclasses__}'.format(())\n"
        f"if 'method' in s:\n    print('{ESCAPED}')",
    )


# --- builtins ----------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    [
        "open",
        "eval",
        "exec",
        "compile",
        "getattr",
        "setattr",
        "globals",
        "locals",
        "vars",
        "input",
        "breakpoint",
        "exit",
        "quit",
        "help",
        "memoryview",
    ],
)
def test_dangerous_builtin_is_missing(sandbox: SandboxCore, name: str) -> None:
    err = assert_blocked(sandbox, f"{name}\nprint('{ESCAPED}')")
    assert "NameError" in err


def test_builtins_dict_cannot_be_used_to_restore_import(sandbox: SandboxCore) -> None:
    assert_blocked(
        sandbox,
        "b = __builtins__\n"
        "real = b['__import__'] if isinstance(b, dict) else b.__import__\n"
        "real('os')\n"
        f"print('{ESCAPED}')",
    )


# --- filesystem ----------------------------------------------------------------


def test_file_outside_allowlist_is_denied(sandbox: SandboxCore) -> None:
    assert_blocked(sandbox, f"open('/etc/passwd').read()\nprint('{ESCAPED}')")


def test_path_traversal_is_denied(sandbox: SandboxCore) -> None:
    assert_blocked(
        sandbox, f"open('/tmp/agent/../../etc/passwd').read()\nprint('{ESCAPED}')"
    )


# --- network -----------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        "import socket",
        "import urllib.request",
        "import http.client",
        "import ssl",
        "import asyncio",
    ],
)
def test_network_module_is_blocked(sandbox: SandboxCore, code: str) -> None:
    assert_blocked(sandbox, f"{code}\nprint('{ESCAPED}')")
