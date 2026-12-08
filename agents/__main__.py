from dotenv import load_dotenv

from agents.app.agent_app import AgentApp

load_dotenv()

app = AgentApp()

# provider = Provider(
#     api_key="OPENROUTER_API_KEY",
#     provider_name="openrouter"
# )
#
# agent = Agent(
#         provider=provider,
#         model="nvidia/nemotron-3-ultra-550b-a55b:free",
#     )
#
# result = agent.call("Create Python code that calculates the hypotenuse")
#
# print(result.response)
