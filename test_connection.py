"""
CertPath - Foundry connection test
Confirms the SDK can authenticate to your Foundry project using your
Azure CLI login (DefaultAzureCredential), bypassing the broken UI wiring.
"""

import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()

endpoint = os.environ["AZURE_AI_PROJECT_ENDPOINT"]
print(f"Connecting to: {endpoint}\n")

with (
    DefaultAzureCredential() as credential,
    AIProjectClient(endpoint=endpoint, credential=credential) as project_client,
):
    print("Connected to Foundry project successfully.\n")

    # List existing agents in the project
    print("Agents in this project:")
    try:
        for agent in project_client.agents.list_agents():
            print(f"  - {agent.name}  (id: {agent.id})")
    except Exception as e:
        print(f"  Could not list agents: {e}")

    print("\nConnection test complete.")
