from agent_framework import WorkflowBuilder
from azure.identity import DefaultAzureCredential
import os
from agent_framework.foundry import FoundryAgent 
from dotenv import load_dotenv
import asyncio

load_dotenv()

AZURE_FOUNDRY_ENDPOINT = os.getenv("AZURE_AI_PROJECT_CONNECTION_STRING")


async def run_agent():
    trends_researcher = FoundryAgent(
        project_endpoint=AZURE_FOUNDRY_ENDPOINT,
        agent_name="trends-researcher",
        agent_version="3",
        credential=DefaultAzureCredential()
    )

    market_analyst = FoundryAgent(
        project_endpoint=AZURE_FOUNDRY_ENDPOINT,
        agent_name="market-analyst",
        agent_version="2",
        credential=DefaultAzureCredential()
    )

    workflow = WorkflowBuilder(
        start_executor=trends_researcher
    ).add_edge(trends_researcher, market_analyst).build()

    events = await workflow.run("Research trends in semiconductor stocks")
    outputs = events.get_outputs()

    for output in outputs:
        if output.messages[0].author_name == "market-analyst":
            print(output.text)
    
    
if __name__ == "__main__":
    asyncio.run(run_agent())