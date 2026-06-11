"""
CertPath Orchestrator
=====================
Runs the full multi-agent certification-readiness flow by calling each
specialist agent in sequence and passing context forward:

  Learning Path Curator -> Study Plan Generator -> Engagement Agent
  -> Assessment Agent -> Manager Insights Agent

Each agent is grounded in the shared Foundry IQ knowledge base (certpath-kb).
This is the orchestration layer for the CertPath hackathon submission.
"""

import os
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

load_dotenv()
ENDPOINT = os.environ["AZURE_AI_PROJECT_ENDPOINT"]

# The 5 specialist agents (names exactly as they appear in Foundry)
LEARNING_PATH_CURATOR = "LearningPathCurator"
STUDY_PLAN_GENERATOR = "StudyPlanGenerator"
ENGAGEMENT_AGENT = "EngagementAgent"
ASSESSMENT_AGENT = "AssessmentAgent"
MANAGER_INSIGHTS_AGENT = "ManagerInsightsAgent"


def call_agent(openai_client, agent_name: str, user_input: str) -> str:
    """Send one input to a named Foundry agent and return its text output."""
    response = openai_client.responses.create(
        extra_body={"agent_reference": {"name": agent_name, "type": "agent_reference"}},
        input=user_input,
    )
    return response.output_text


def run_certpath(role: str, certification: str, hours_per_week: int,
                 meeting_hours: int, focus_hours: int, preferred_slot: str,
                 practice_score: int):
    """Run the full CertPath multi-agent flow for one learner."""

    with (
        DefaultAzureCredential() as cred,
        AIProjectClient(endpoint=ENDPOINT, credential=cred) as project,
    ):
        openai = project.get_openai_client()

        print("=" * 70)
        print(f"  CERTPATH  |  {role}  ->  {certification}")
        print("=" * 70)

        # --- Stage 1: Learning Path Curator ---
        print("\n[1/5] Learning Path Curator ...")
        curator_input = (
            f"I am a {role} targeting the {certification} certification. "
            f"Suggest a learning path."
        )
        learning_path = call_agent(openai, LEARNING_PATH_CURATOR, curator_input)
        print(learning_path)

        # --- Stage 2: Study Plan Generator (uses the learning path) ---
        print("\n[2/5] Study Plan Generator ...")
        plan_input = (
            f"Here is the learning path for a {role} targeting {certification}:\n\n"
            f"{learning_path}\n\n"
            f"The learner has {hours_per_week} hours per week to study. "
            f"Build a capacity-aware study plan."
        )
        study_plan = call_agent(openai, STUDY_PLAN_GENERATOR, plan_input)
        print(study_plan)

        # --- Stage 3: Engagement Agent (uses the study plan + work signals) ---
        print("\n[3/5] Engagement Agent ...")
        engagement_input = (
            f"Study plan requires {hours_per_week} hours per week:\n\n{study_plan}\n\n"
            f"The learner has {meeting_hours} meeting hours per week, "
            f"{focus_hours} focus hours, and prefers studying in the {preferred_slot}. "
            f"Recommend study windows and reminders."
        )
        engagement = call_agent(openai, ENGAGEMENT_AGENT, engagement_input)
        print(engagement)

        # --- Stage 4: Assessment Agent (checks readiness) ---
        print("\n[4/5] Assessment Agent ...")
        assessment_input = (
            f"Generate 3 practice questions for {certification}. "
            f"The learner's current practice score is {practice_score}%. "
            f"Are they ready for the exam?"
        )
        assessment = call_agent(openai, ASSESSMENT_AGENT, assessment_input)
        print(assessment)

        # --- Stage 5: Manager Insights Agent (team-level view) ---
        print("\n[5/5] Manager Insights Agent ...")
        manager_input = (
            f"Give a readiness overview for a data team where members are preparing "
            f"for Azure certifications like {certification}. A typical member has "
            f"{meeting_hours} meeting hours per week and a practice score around "
            f"{practice_score}%. What are the risk areas and recommended actions?"
        )
        manager = call_agent(openai, MANAGER_INSIGHTS_AGENT, manager_input)
        print(manager)

        print("\n" + "=" * 70)
        print("  CERTPATH FLOW COMPLETE")
        print("=" * 70)

        return {
            "learning_path": learning_path,
            "study_plan": study_plan,
            "engagement": engagement,
            "assessment": assessment,
            "manager_insights": manager,
        }


if __name__ == "__main__":
    # Demo run — a Data Analyst moving toward Data Scientist, targeting DP-100
    run_certpath(
        role="Data Analyst",
        certification="DP-100",
        hours_per_week=8,
        meeting_hours=22,
        focus_hours=10,
        preferred_slot="morning",
        practice_score=68,
    )
