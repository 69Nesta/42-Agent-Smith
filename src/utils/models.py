from pydantic import BaseModel


class MinimalSource(BaseModel):
    language: str
    first_character_index: int
    last_character_index: int
    context: str
