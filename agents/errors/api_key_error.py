from agents.errors.provider_error import ProviderError


class ApiKeyError(ProviderError):
    def __init__(self, message: str, *args: object) -> None:
        super().__init__(f"ApiKeyError: {message}", *args)
