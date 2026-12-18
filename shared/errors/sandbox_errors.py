class SandboxError(BaseException):
    pass


class SandboxWorkerError(SandboxError):
    pass


class SandboxInterrupted(KeyboardInterrupt):
    stdout: str
    stderr: str

    def __init__(self, stdout: str, stderr: str, *args: object) -> None:
        super().__init__(*args)
        self.stdout = stdout
        self.stderr = stderr


class SandboxSecurityError(Exception):
    """Sandboxed code uses a forbidden construct."""
