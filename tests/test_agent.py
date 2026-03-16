import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.workflow_builder import plan_to_n8n_workflow


def test_plan_to_n8n_workflow_basic():
    plan = {
        "task_summary": "Fetch AI news",
        "steps": [
            {
                "step_number": 1,
                "action": "fetch_data",
                "description": "Fetch news from API",
                "params": {"url": "https://newsapi.org/v2/everything?q=AI"},
            },
            {
                "step_number": 2,
                "action": "process_data",
                "description": "Summarize results",
                "params": {"operation": "summarize", "instructions": "Summarize the articles"},
            },
        ],
        "notification": {"channel": "email", "message_template": "Here are your results"},
    }

    workflow = plan_to_n8n_workflow(plan)

    assert "name" in workflow
    assert "nodes" in workflow
    assert "connections" in workflow
    # Trigger + 2 steps = 3 nodes
    assert len(workflow["nodes"]) == 3


def test_plan_to_n8n_workflow_with_notification():
    plan = {
        "task_summary": "Test task",
        "steps": [
            {
                "step_number": 1,
                "action": "fetch_data",
                "description": "Fetch data",
                "params": {"url": "https://example.com/api"},
            },
        ],
        "notification": {"channel": "email", "message_template": "Done!"},
    }

    workflow = plan_to_n8n_workflow(
        plan, notification_channel="email", notification_recipient="test@test.com"
    )

    # Trigger + fetch + notification = 3 nodes
    assert len(workflow["nodes"]) == 3
    # Last node should be email
    last_node = workflow["nodes"][-1]
    assert "Email" in last_node["name"] or "email" in last_node["type"]


def test_plan_to_n8n_workflow_telegram():
    plan = {
        "task_summary": "Alert me",
        "steps": [
            {
                "step_number": 1,
                "action": "web_search",
                "description": "Search web",
                "params": {"query": "stock prices"},
            },
        ],
        "notification": {"channel": "telegram", "message_template": "Results ready"},
    }

    workflow = plan_to_n8n_workflow(
        plan, notification_channel="telegram", notification_recipient="123456"
    )

    assert len(workflow["nodes"]) == 3
    last_node = workflow["nodes"][-1]
    assert "Telegram" in last_node["name"] or "telegram" in last_node["type"]
