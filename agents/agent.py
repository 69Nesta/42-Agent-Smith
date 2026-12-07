import dspy


class AgentSignature(dspy.Signature):
    """You are an AI assistant. Answer in natural language.
    When code is useful, put it in Markdown code blocks with the language,
    e.g. ```python ... ```."""

    question: str = dspy.InputField()
    history: str = dspy.InputField()
    response: str = dspy.OutputField()

class Agent:
    provider: str
    model: str
    api_key: str
    agent: dspy.Predict
    history: str

    def __init__(
        self,
        provider: str,
        model: str,
        api_key: str,
    ) -> None:
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.agent = dspy.Predict(AgentSignature)
        self.history = ""

        lm = dspy.LM(
            f"{self.provider}/{self.model}",
            api_key=self.api_key,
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
