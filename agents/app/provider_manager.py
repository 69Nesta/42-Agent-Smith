from __future__ import annotations

import json
from pathlib import Path

from ..utils.models import Provider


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

    @classmethod
    def from_file(cls, file_path: str | Path) -> ProviderManager:
        manager = cls()
        with open(file_path) as file:
            for data in json.load(file):
                manager.add_provider(Provider(**data))
        return manager
