from .sandbox import Sandbox
from .sandbox_cli import SandboxCLI
from .sandbox_config import SandboxConfig


def main():
    cli: SandboxCLI = SandboxCLI()

    sandbox_config: SandboxConfig = cli.get_sandbox_config()
    sandbox: Sandbox = Sandbox(
        sandbox_config, callback_final_answer=lambda code: print(code)
    )
    sandbox.interactive()


if __name__ == "__main__":
    main()
