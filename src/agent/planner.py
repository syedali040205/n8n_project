"""ADK-based planning agent that decomposes natural language tasks into workflow steps."""

import json

import structlog
from google import genai
from google.adk import Agent, Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

from src.agent.tools import fetch_url_tool, web_search_tool
from src.config import settings

logger = structlog.get_logger()

PLANNER_INSTRUCTION = """You are a workflow planning agent. Your job is to take a user's natural language
request and decompose it into a structured workflow plan.

For each request, produce a JSON plan with the following structure:
{
    "task_summary": "Brief summary of what the user wants",
    "steps": [
        {
            "step_number": 1,
            "action": "fetch_data|process_data|send_notification|web_search|scrape_url",
            "description": "What this step does",
            "params": {
                // Action-specific parameters
            }
        }
    ],
    "notification": {
        "channel": "email|telegram|none",
        "message_template": "Template for the notification message"
    }
}

Available actions:
- fetch_data: Make an HTTP GET request to an API. params: {url, headers}
- process_data: Transform/filter/summarize data. params: {operation, instructions}
- web_search: Search the web. params: {query}
- scrape_url: Fetch content from a URL. params: {url}
- send_notification: Send result to user. params: {channel, recipient}

IMPORTANT: Always respond with ONLY the JSON plan, no other text. Ensure the plan is realistic
and executable. If the request is unclear, create a reasonable interpretation.
"""


async def plan_task(user_input: str) -> dict:
    """Use ADK agent to decompose a natural language task into a workflow plan."""
    logger.info("agent_planning_started", input=user_input)

    client = genai.Client(api_key=settings.google_api_key)

    planner_agent = Agent(
        name="workflow_planner",
        model=settings.gemini_model,
        instruction=PLANNER_INSTRUCTION,
        tools=[web_search_tool, fetch_url_tool],
    )

    session_service = InMemorySessionService()
    session = await session_service.create_session(
        app_name="workflow_planner",
        user_id="system",
    )

    runner = Runner(
        agent=planner_agent,
        app_name="workflow_planner",
        session_service=session_service,
    )

    user_message = genai_types.Content(
        role="user",
        parts=[genai_types.Part(text=user_input)],
    )

    plan_text = ""
    async for event in runner.run_async(
        user_id="system",
        session_id=session.id,
        new_message=user_message,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            plan_text = event.content.parts[0].text
            break

    logger.info("agent_planning_completed", plan_preview=plan_text[:200])

    # Parse the JSON plan from the agent response
    try:
        # Strip markdown code fences if present
        cleaned = plan_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]
        plan = json.loads(cleaned)
    except (json.JSONDecodeError, IndexError) as e:
        logger.error("agent_plan_parse_error", error=str(e), raw=plan_text[:500])
        plan = {
            "task_summary": user_input,
            "steps": [
                {
                    "step_number": 1,
                    "action": "process_data",
                    "description": f"Process request: {user_input}",
                    "params": {"operation": "general", "instructions": user_input},
                }
            ],
            "notification": {"channel": "none", "message_template": ""},
        }

    return plan
