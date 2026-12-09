from __future__ import annotations

import os
from dataclasses import dataclass

import litellm
from pydantic import BaseModel, field_validator, model_validator

from ..errors import ApiKeyError, ProviderError


class Provider(BaseModel):
    provider_name: str
    api_key: str
    model_list: list[str] = []

    @field_validator("provider_name")
    @classmethod
    def check_provider(cls, value: str) -> str:
        if value not in litellm.provider_list:
            raise ProviderError(f"Unknown provider '{value}'")
        return value

    @field_validator("api_key")
    @classmethod
    def check_api_key(cls, value: str) -> str:
        if os.environ.get(value) is None:
            raise ApiKeyError(f"No environment variable named '{value}'")
        return value

    @model_validator(mode="after")
    def load_models(self) -> Provider:
        models = litellm.get_valid_models(
            check_provider_endpoint=True,
            custom_llm_provider=self.provider_name,
            api_key=os.environ[self.api_key],
        )
        models = []

        if not models:
            models = list(litellm.models_by_provider.get(self.provider_name, []))

        prefix = f"{self.provider_name}/"
        self.model_list = sorted({m.removeprefix(prefix) for m in models})
        return self


class AgentConfig(BaseModel):
    provider: str
    model: str


@dataclass
class HistoryEntry:
    author: str
    content: str
