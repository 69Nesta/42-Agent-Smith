import os

import dspy

from agents.utils.models import Provider


class AgentSignature(dspy.Signature):
    """You are an AI assistant. Answer in natural language.
    When code is useful, put it in Markdown code blocks with the language,
    e.g. ```python ... ```."""

    question: str = dspy.InputField()
    history: str = dspy.InputField()
    response: str = dspy.OutputField()

class Agent:
    agent: dspy.Predict
    provider: Provider
    history: str
    lm: dspy.LM
    model: str

    def __init__(
        self,
        provider: Provider,
        model: str,
    ) -> None:
        self.provider = provider
        self.model = model

        self.agent = dspy.Predict(AgentSignature)
        self.history = ""

        self.lm = dspy.LM(
            f"{self.provider.provider_name}/{self.model}",
            api_key=os.environ.get(self.provider.api_key),
        )

    def clear_history(self) -> None:
        self.history = ""

    def add_history(self, value: str) -> None:
        self.history += "\n" + value

    def call(self, question: str) -> dspy.Prediction:
        with dspy.context(lm=self.lm, adapter=dspy.ChatAdapter()):
            result = self.agent(
                question=question,
                history=self.history
            )

        # TODO handle invalid key: dspy.utils.exceptions.LMAuthError

        self.add_history(question)

        # TODO: add to history result after sandbox execution

        return result
