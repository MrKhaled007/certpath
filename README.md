# CertPath — Azure Certification Readiness Agent

> A multi-agent system on **Microsoft Foundry** that helps data & AI teams prepare for Microsoft Azure certifications. Five specialist agents reason in sequence — grounded in **Foundry IQ** — to turn a learner's role and goal into a cited learning path, a workload-aware study plan, smart engagement, a readiness assessment, and a manager-level risk view.

**Agents League Hackathon @ AI Skills Fest 2026 · Reasoning Agents track**

---

## What it does

A learner enters their role, target certification, weekly study hours, and real work pattern (meeting load, focus time, preferred study slot) plus their current practice score. CertPath then runs a **five-stage reasoning pipeline**, where each agent's output feeds the next:

```
Learning Path Curator → Study Plan Generator → Engagement Agent → Assessment Agent → Manager Insights Agent
```

Every agent is grounded in a **Foundry IQ knowledge base** built from synthetic Azure certification documents, so answers are cited and consistent rather than free-text guesses.

---

## The five agents

| # | Agent | Role | Grounding |
| --- | --- | --- | --- |
| 1 | **Learning Path Curator** | Maps a role + certification target to skill areas and a study sequence | Foundry IQ |
| 2 | **Study Plan Generator** | Converts the path into a capacity-aware week-by-week schedule | Foundry IQ |
| 3 | **Engagement Agent** | Recommends study windows and reminders that fit the learner's work pattern (Work IQ-style signals) | Foundry IQ |
| 4 | **Assessment Agent** | Generates grounded, cited practice questions and interprets exam readiness | Foundry IQ |
| 5 | **Manager Insights Agent** | Surfaces team-level readiness, risk areas, and recommended manager actions | Foundry IQ |

A sixth agent, the **CertPath Orchestrator**, coordinates routing for conversational use; the end-to-end pipeline is driven by `orchestrator.py` / `backend.py`.

---

## Microsoft IQ integration

CertPath uses **Foundry IQ** as its grounding layer — the headline requirement of the hackathon.

- A Foundry IQ knowledge base (`certpath-kb`) is built from six synthetic certification documents.
- Agents retrieve from it via agentic retrieval over the Foundry IQ MCP endpoint, returning **cited** answers.
- The design also models **Work IQ-style** work signals (meeting hours, focus hours, preferred slots) in the Engagement Agent, and **Fabric IQ-style** semantic relationships (role → certification → skill → readiness) across the knowledge base.

---

## Architecture

![CertPath architecture](architecture.svg)

```
                          ┌──────────────────────────┐
   Learner profile  ─────▶│   CertPath Pipeline       │
   (role, cert, hours,    │   (orchestrator / API)    │
    work pattern, score)  └────────────┬─────────────┘
                                        │ sequential hand-off
        ┌──────────────┬───────────────┼───────────────┬──────────────┐
        ▼              ▼               ▼               ▼              ▼
  Learning Path   Study Plan     Engagement      Assessment     Manager
    Curator        Generator        Agent           Agent       Insights
        │              │               │               │              │
        └──────────────┴───────────────┴───────────────┴──────────────┘
                                        │
                              ┌─────────▼─────────┐
                              │   Foundry IQ KB    │  (certpath-kb)
                              │  6 synthetic docs  │  Azure AI Search index
                              └────────────────────┘
```

---

## Tech stack

- **Microsoft Foundry** — agent hosting, gpt-4.1, Foundry IQ knowledge base
- **Azure AI Search** — retrieval index behind Foundry IQ
- **Python** — `azure-ai-projects` SDK (Responses API), orchestration
- **FastAPI + SSE** — streaming backend API
- **HTML/CSS/JS** — single-page streaming front-end
- **Synthetic data only** — no real PII or customer data

---

## Repository structure

```
certpath/
├── README.md
├── architecture.svg          # architecture diagram
├── orchestrator.py           # runs the 5-agent pipeline end to end (CLI)
├── backend.py                # FastAPI server, streams each stage (SSE)
├── index.html                # streaming front-end UI
├── list_agents.py            # helper: list agents in the Foundry project
├── test_connection.py        # helper: verify SDK auth to the project
├── requirements.txt
├── .env.example
├── .gitignore
└── knowledge_base/           # the 6 synthetic grounding documents
    ├── 01_certification_framework.md
    ├── 02_dp100_guide.md
    ├── 03_pl300_guide.md
    ├── 04_ai102_guide.md
    ├── 05_dp203_guide.md
    └── 06_team_learning_patterns.md
```

---

## Running it locally

### Prerequisites
- Python 3.10+
- An Azure subscription with a Microsoft Foundry project
- The five agents created in Foundry (see **Setup**), each connected to the `certpath-kb` Foundry IQ knowledge base
- Azure CLI logged in: `az login`

### Install
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### Configure
Copy `.env.example` to `.env` and set your project endpoint:
```
AZURE_AI_PROJECT_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>
```

### Run the API + UI
```bash
uvicorn backend:app --reload --port 8000
```
Open **http://127.0.0.1:8000**, enter a learner profile, and run the readiness pipeline.

### Run the pipeline from the CLI
```bash
python orchestrator.py
```

---

## Setup (Foundry)

1. Create a Foundry project and deploy a **gpt-4.1** model (gpt-4.1 supports the MCP transport used by Foundry IQ).
2. Create an **Azure AI Search** resource and a **Foundry IQ knowledge base** (`certpath-kb`); upload the six documents in `knowledge_base/`.
3. Create the five agents (instructions for each are in `/agents_instructions/`), and connect each to `certpath-kb`.
4. Grant the **Foundry project managed identity** the `Search Index Data Reader` and `Search Index Data Contributor` roles on the Search resource (see note below).

### Note: the Foundry IQ 403 fix
When connecting agents to a Foundry IQ knowledge base, retrieval may fail with `HTTP 403 Forbidden` on the `/knowledgebases/<kb>/mcp` endpoint. The cause is that the knowledge base MCP endpoint authenticates as the **Foundry _project_ managed identity** — not the Foundry account/resource identity. The fix is to assign the Search index roles to the **project** identity (the "Foundry project" resource type in the RBAC picker), then wait for propagation. This was the single hardest issue in the build and is documented here for anyone hitting the same wall.

---

## Responsible AI & data

- **Synthetic data only.** All certification documents, learner records, and team statistics are fabricated for demonstration. No real names, emails, PII, or customer data.
- Agents are instructed to answer **only** from the grounded knowledge base and to decline out-of-scope requests.
- The system is transparent that users are interacting with AI, and citations are preserved so recommendations are traceable.

---

## Hackathon alignment

- Multi-agent system aligned to the certification-learning scenario ✓
- Built on Microsoft Foundry ✓
- Multi-step reasoning with sequential hand-off ✓
- At least one Microsoft IQ layer (Foundry IQ) ✓
- Synthetic data only ✓
- Demoable, documented, public repo ✓

---

*Built for the Microsoft Agents League Hackathon, AI Skills Fest 2026.*
