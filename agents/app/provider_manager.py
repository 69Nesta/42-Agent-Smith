from agents.utils.models import Provider


class ProviderManager:
    providers: list[Provider]
    actual_provider: Provider | None

    def __init__(self) -> None:
        self.providers = []
        self.actual_provider = None

    def add_provider(self, provider: Provider) -> None:
        self.providers.append(provider)
        if self.actual_provider is None:
            self.actual_provider = provider

    def remove_provider(self, provider: Provider) -> None:
        if provider in self.providers:
            self.providers.remove(provider)

        if self.actual_provider is provider:
            if self.providers != []:
                self.actual_provider = self.providers[0]
            else:
                self.actual_provider = None
