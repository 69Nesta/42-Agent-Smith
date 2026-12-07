from dotenv import load_dotenv

from agents.agent import Agent
from agents.utils.models import Provider

load_dotenv()

agent = Agent(
        provider=Provider(
            api_key="OPENROUTER_API_KEY",
            provider_name="openrouter"
        ),
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
    )

result = agent.call("Create Python code that calculates the hypotenuse")

print(result.response)
