"""List all agents in the Foundry project with their IDs."""
import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()
endpoint = os.environ["AZURE_AI_PROJECT_ENDPOINT"]

with (
    DefaultAzureCredential() as cred,
    AIProjectClient(endpoint=endpoint, credential=cred) as client,
):
    print("Agents in project:\n")
    # Try the OpenAI-compatible client (Responses-based agents in 2.2.0)
    oai = client.get_openai_client()
    try:
        # Agents are exposed as assistants via the OpenAI-compatible surface
        agents = oai.beta.assistants.list()
        for a in agents.data:
            print(f"  name: {a.name:25s}  id: {a.id}")
    except Exception as e:
        print(f"assistants.list failed: {e}\n")
        # Fallback: iterate the projects agents operation
        try:
            for a in client.agents.list():
                print(f"  name: {getattr(a, 'name', '?'):25s}  id: {getattr(a, 'id', '?')}")
        except Exception as e2:
            print(f"agents.list also failed: {e2}")
