import os

from dotenv import load_dotenv

from agents.agent import Agent

load_dotenv()

agent = Agent(
        provider="openrouter",
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
        api_key=os.environ.get("OPENROUTER_API_KEY")
    )

result = agent.call("Create Python code that calculates the hypotenuse")

print(result.response)
