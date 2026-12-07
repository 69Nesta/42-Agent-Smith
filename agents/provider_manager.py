from agents.utils.models import Provider


class ProviderManager:
    providers: list[Provider]

    def __init__(self) -> None:
        self.providers = []

    def add_provider(self, provider: Provider) -> None:
        self.providers.append(provider)
