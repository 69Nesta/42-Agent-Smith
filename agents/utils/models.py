from pydantic import BaseModel


class Provider(BaseModel):
    provider_name: str
    api_key: str
