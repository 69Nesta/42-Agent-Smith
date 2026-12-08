import os

import litellm

from .utils.models import Provider

SYSTEM_PROMPT = """You are an AI assistant. Answer in natural language.
When code is useful, put it in Markdown code blocks with the language,
e.g. ```python ... ```."""


class Agent:
    provider: Provider
    model: str

    def __init__(
        self,
        provider: Provider,
        model: str,
    ) -> None:
        self.provider = provider
        self.model = model

    def call(self, question: str, history: str = "") -> str:
        user = f"Conversation so far:\n{history}\n\n{question}" if history else question
        result = litellm.completion(
            model=f"{self.provider.provider_name}/{self.model}",
            api_key=os.environ.get(self.provider.api_key),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user},
            ],
        )

        # TODO handle invalid key: litellm.AuthenticationError

        return result.choices[0].message.content or ""  # pyright: ignore
