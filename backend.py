"""
CertPath Backend (FastAPI + SSE)
================================
Wraps the CertPath multi-agent orchestration as a web API.
Streams each agent's output to the browser as it completes,
so the front-end can show the 5-agent flow stage by stage.

Run locally with:
    uvicorn backend:app --reload --port 8000
"""

import os
import json
import asyncio
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()
ENDPOINT = os.environ["AZURE_AI_PROJECT_ENDPOINT"]

# Agent names exactly as they appear in Foundry
LEARNING_PATH_CURATOR = "LearningPathCurator"
STUDY_PLAN_GENERATOR = "StudyPlanGenerator"
ENGAGEMENT_AGENT = "EngagementAgent"
ASSESSMENT_AGENT = "AssessmentAgent"
MANAGER_INSIGHTS_AGENT = "ManagerInsightsAgent"

app = FastAPI(title="CertPath API")

# Allow the local front-end to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class LearnerRequest(BaseModel):
    role: str
    certification: str
    hours_per_week: int
    meeting_hours: int
    focus_hours: int
    preferred_slot: str
    practice_score: int


def call_agent(openai_client, agent_name: str, user_input: str) -> str:
    """Send one input to a named Foundry agent and return its text output."""
    response = openai_client.responses.create(
        extra_body={"agent_reference": {"name": agent_name, "type": "agent_reference"}},
        input=user_input,
    )
    return response.output_text


def sse(stage: str, label: str, status: str, content: str = "") -> str:
    """Format a Server-Sent Event message."""
    payload = {"stage": stage, "label": label, "status": status, "content": content}
    return f"data: {json.dumps(payload)}\n\n"


async def run_flow(req: LearnerRequest):
    """Generator that yields SSE events as each agent completes."""

    # We run the (blocking) Azure calls in a thread so we don't block the event loop
    loop = asyncio.get_event_loop()

    with (
        DefaultAzureCredential() as cred,
        AIProjectClient(endpoint=ENDPOINT, credential=cred) as project,
    ):
        openai = project.get_openai_client()

        # --- Stage 1: Learning Path Curator ---
        yield sse("1", "Learning Path Curator", "running")
        curator_input = (
            f"I am a {req.role} targeting the {req.certification} certification. "
            f"Suggest a learning path."
        )
        learning_path = await loop.run_in_executor(
            None, call_agent, openai, LEARNING_PATH_CURATOR, curator_input
        )
        yield sse("1", "Learning Path Curator", "done", learning_path)

        # --- Stage 2: Study Plan Generator ---
        yield sse("2", "Study Plan Generator", "running")
        plan_input = (
            f"Here is the learning path for a {req.role} targeting {req.certification}:\n\n"
            f"{learning_path}\n\n"
            f"The learner has {req.hours_per_week} hours per week to study. "
            f"Build a capacity-aware study plan."
        )
        study_plan = await loop.run_in_executor(
            None, call_agent, openai, STUDY_PLAN_GENERATOR, plan_input
        )
        yield sse("2", "Study Plan Generator", "done", study_plan)

        # --- Stage 3: Engagement Agent ---
        yield sse("3", "Engagement Agent", "running")
        engagement_input = (
            f"Study plan requires {req.hours_per_week} hours per week:\n\n{study_plan}\n\n"
            f"The learner has {req.meeting_hours} meeting hours per week, "
            f"{req.focus_hours} focus hours, and prefers studying in the "
            f"{req.preferred_slot}. Recommend study windows and reminders."
        )
        engagement = await loop.run_in_executor(
            None, call_agent, openai, ENGAGEMENT_AGENT, engagement_input
        )
        yield sse("3", "Engagement Agent", "done", engagement)

        # --- Stage 4: Assessment Agent ---
        yield sse("4", "Assessment Agent", "running")
        assessment_input = (
            f"Generate 3 practice questions for {req.certification}. "
            f"The learner's current practice score is {req.practice_score}%. "
            f"Are they ready for the exam?"
        )
        assessment = await loop.run_in_executor(
            None, call_agent, openai, ASSESSMENT_AGENT, assessment_input
        )
        yield sse("4", "Assessment Agent", "done", assessment)

        # --- Stage 5: Manager Insights Agent ---
        yield sse("5", "Manager Insights Agent", "running")
        manager_input = (
            f"Give a readiness overview for a data team where members are preparing "
            f"for Azure certifications like {req.certification}. A typical member has "
            f"{req.meeting_hours} meeting hours per week and a practice score around "
            f"{req.practice_score}%. What are the risk areas and recommended actions?"
        )
        manager = await loop.run_in_executor(
            None, call_agent, openai, MANAGER_INSIGHTS_AGENT, manager_input
        )
        yield sse("5", "Manager Insights Agent", "done", manager)

        # --- Done ---
        yield sse("done", "Complete", "complete")


@app.post("/run")
async def run(req: LearnerRequest):
    return StreamingResponse(run_flow(req), media_type="text/event-stream")


@app.get("/")
async def index():
    # Serve the front-end if present in the same folder
    if os.path.exists("index.html"):
        return FileResponse("index.html")
    return {"status": "CertPath API running. POST to /run."}


@app.get("/health")
async def health():
    return {"status": "ok"}
