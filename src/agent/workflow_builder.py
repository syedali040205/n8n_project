"""Converts an agent plan into an n8n workflow JSON definition."""

import uuid

import structlog

from src.n8n.templates import (
    build_workflow,
    make_code_node,
    make_http_request_node,
    make_manual_trigger_node,
    make_send_email_node,
    make_telegram_node,
)

logger = structlog.get_logger()

ACTION_MAP = {
    "fetch_data": "http_request",
    "web_search": "http_request",
    "scrape_url": "http_request",
    "process_data": "code",
    "send_notification": "notification",
}


def plan_to_n8n_workflow(
    plan: dict,
    notification_channel: str | None = None,
    notification_recipient: str | None = None,
) -> dict:
    """Convert an agent-generated plan into an n8n workflow definition."""
    workflow_name = f"auto_{plan.get('task_summary', 'task')[:40]}_{uuid.uuid4().hex[:6]}"
    nodes = []
    connections: dict[str, dict] = {}

    # Start with manual trigger
    trigger = make_manual_trigger_node(position=[50, 300])
    nodes.append(trigger)
    prev_node_name = trigger["name"]

    x_pos = 250
    for step in plan.get("steps", []):
        action = step.get("action", "process_data")
        params = step.get("params", {})
        node_id = f"step_{step.get('step_number', len(nodes))}"
        mapped_type = ACTION_MAP.get(action, "code")

        if mapped_type == "http_request":
            url = params.get("url", params.get("query", "https://example.com"))
            if action == "web_search":
                url = f"https://www.google.com/search?q={url}"
            node = make_http_request_node(node_id, url, position=[x_pos, 300])

        elif mapped_type == "code":
            instructions = params.get("instructions", step.get("description", "process data"))
            js_code = f"""
// Auto-generated processing step
// Task: {instructions}
const items = $input.all();
const processed = items.map(item => {{
  return {{
    json: {{
      ...item.json,
      processed: true,
      step: "{node_id}"
    }}
  }};
}});
return processed;
"""
            node = make_code_node(node_id, js_code, position=[x_pos, 300])

        elif mapped_type == "notification":
            channel = notification_channel or params.get("channel", "email")
            recipient = notification_recipient or params.get("recipient", "")
            msg_template = plan.get("notification", {}).get(
                "message_template", "Task completed. Results: {{$json}}"
            )

            if channel == "telegram":
                node = make_telegram_node(
                    node_id, recipient, msg_template, position=[x_pos, 300]
                )
            else:
                node = make_send_email_node(
                    node_id, recipient, f"[Agent] {workflow_name}", msg_template,
                    position=[x_pos, 300],
                )
        else:
            node = make_code_node(
                node_id, "return $input.all();", position=[x_pos, 300]
            )

        nodes.append(node)

        # Connect previous node to this one
        connections[prev_node_name] = {
            "main": [[{"node": node["name"], "type": "main", "index": 0}]]
        }
        prev_node_name = node["name"]
        x_pos += 200

    # If no notification step exists and a channel is specified, add one
    has_notification = any(s.get("action") == "send_notification" for s in plan.get("steps", []))
    if not has_notification and notification_channel and notification_recipient:
        node_id = "notify_final"
        msg = plan.get("notification", {}).get(
            "message_template", "Task completed. Results attached."
        )
        if notification_channel == "telegram":
            node = make_telegram_node(node_id, notification_recipient, msg, position=[x_pos, 300])
        else:
            node = make_send_email_node(
                node_id, notification_recipient, f"[Agent] {workflow_name}", msg,
                position=[x_pos, 300],
            )
        nodes.append(node)
        connections[prev_node_name] = {
            "main": [[{"node": node["name"], "type": "main", "index": 0}]]
        }

    workflow = build_workflow(workflow_name, nodes, connections)
    logger.info("workflow_built", name=workflow_name, node_count=len(nodes))
    return workflow
