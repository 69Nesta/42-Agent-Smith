class ProviderError(BaseException):
    def __init__(self, message: str, *args: object) -> None:
        super().__init__(f"ProviderError: {message}", *args)
