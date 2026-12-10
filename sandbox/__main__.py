from sandbox.sandbox_config import SandboxConfig

from .sandbox import Sandbox


def main():
    config: SandboxConfig = SandboxConfig()
    sandbox: Sandbox = Sandbox(config)

    sandbox.interactive()


if __name__ == "__main__":
    main()
