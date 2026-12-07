import os

import litellm
from pydantic import BaseModel, field_validator

from agents.errors import ApiKeyError, ProviderError


class Provider(BaseModel):
    provider_name: str
    api_key: str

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
