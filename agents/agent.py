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
    provider: Provider
    model: str
    agent: dspy.Predict
    history: str

    def __init__(
        self,
        provider: Provider,
        model: str,
    ) -> None:
        self.provider = provider
        self.model = model
        self.agent = dspy.Predict(AgentSignature)
        self.history = ""

        lm = dspy.LM(
            f"{self.provider.provider_name}/{self.model}",
            api_key=self.provider.api_key,
        )

        dspy.configure(
            lm=lm,
            adapter=dspy.ChatAdapter(),
        )

    def clear_history(self) -> None:
        self.history = ""

    def add_history(self, value: str) -> None:
        self.history += "\n" + value

    def call(self, question: str) -> dspy.Prediction:
        result = self.agent(
            question=question,
            history=self.history
        )

        self.add_history(question)

        return result
