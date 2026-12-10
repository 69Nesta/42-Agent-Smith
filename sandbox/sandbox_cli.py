from argparse import ArgumentParser, Namespace, RawDescriptionHelpFormatter
from pathlib import Path

from pydantic_core import ValidationError

from utils import Logger, LogLevel

from .sandbox_config import SandboxConfig


class SandboxCLI:
    parser: ArgumentParser
    args: Namespace

    def __init__(self) -> None:
        self.parser = self._build_parser()
        self.args = self.parser.parse_args()

    def get_sandbox_config(self) -> SandboxConfig:
        if self.args.sandbox_config is not None:
            try:
                return SandboxConfig.from_json_file(self.args.sandbox_config)
            except FileNotFoundError:
                Logger.log(
                    f"Sandbox config not found: {self.args.sandbox_config}",
                    log_level=LogLevel.ERROR,
                )
            except (ValidationError, ValueError) as e:
                Logger.log(f"Invalid sandbox config: {e}", log_level=LogLevel.ERROR)
            except OSError as e:
                Logger.log(
                    f"Could not read sandbox config: {e}", log_level=LogLevel.ERROR
                )

        return SandboxConfig()

    @staticmethod
    def _build_parser() -> ArgumentParser:
        parser: ArgumentParser = ArgumentParser(
            prog="sandbox",
            description=(
                "Agent Smith's sandbox: an interactive REPL that executes Python "
                "code in a restricted environment (import allowlist, filesystem "
                "allowlist, no network, execution timeout, memory limit, "
                "restricted builtins). Connected MCP tools are exposed as Python "
                "functions, and final_answer() is always available. "
                "Exit with '/exit' or Ctrl+D."
            ),
            epilog=(
                """examples:
      uv run sandbox
      uv run sandbox sandbox_template.json
      uv run sandbox --mcp-stdio "python mcp_tools_mbpp.py" sandbox_template.json
      uv run sandbox --mcp-server http://localhost:8000/mcp
      uv run sandbox --mcp-stdio "python mcp_tools_swebench.py" sandbox_template.json"""
            ),
            formatter_class=RawDescriptionHelpFormatter,
        )

        parser.add_argument(
            "sandbox_config",
            type=Path,
            nargs="?",
            default=None,
            metavar="CONFIG",
            help=(
                "path to a JSON sandbox configuration file (SandboxConfig: "
                "authorized_imports, allowed_directories, "
                "max_execution_time_seconds, max_memory_mb). "
                "If omitted, the default configuration is used."
            ),
        )

        mcp_group = parser.add_mutually_exclusive_group(required=False)
        mcp_group.add_argument(
            "--mcp-stdio",
            metavar="COMMAND",
            default=None,
            help=(
                "launch an MCP server as a subprocess and connect over stdio, "
                'e.g. "python mcp_tools_mbpp.py". Its tools, resources and '
                "prompts are exposed in the sandbox namespace."
            ),
        )
        mcp_group.add_argument(
            "--mcp-server",
            metavar="URL",
            default=None,
            help=(
                "connect to an already running MCP server over streamable HTTP, "
                "e.g. http://localhost:8000/mcp."
            ),
        )
        return parser
