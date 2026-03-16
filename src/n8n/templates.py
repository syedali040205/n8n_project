"""Pre-built n8n workflow templates for common automation patterns."""


def build_workflow(name: str, nodes: list[dict], connections: dict) -> dict:
    return {
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "settings": {
            "executionOrder": "v1",
        },
    }


def make_http_request_node(node_id: str, url: str, method: str = "GET", position: list | None = None) -> dict:
    return {
        "id": node_id,
        "name": f"HTTP_{node_id}",
        "type": "n8n-nodes-base.httpRequest",
        "typeVersion": 4,
        "position": position or [250, 300],
        "parameters": {
            "url": url,
            "method": method,
            "options": {},
        },
    }


def make_code_node(node_id: str, js_code: str, position: list | None = None) -> dict:
    return {
        "id": node_id,
        "name": f"Code_{node_id}",
        "type": "n8n-nodes-base.code",
        "typeVersion": 2,
        "position": position or [450, 300],
        "parameters": {
            "jsCode": js_code,
        },
    }


def make_send_email_node(
    node_id: str, to: str, subject: str, body: str, position: list | None = None
) -> dict:
    return {
        "id": node_id,
        "name": f"Email_{node_id}",
        "type": "n8n-nodes-base.emailSend",
        "typeVersion": 2,
        "position": position or [650, 300],
        "parameters": {
            "fromEmail": "={{$env.SMTP_USER}}",
            "toEmail": to,
            "subject": subject,
            "text": body,
        },
    }


def make_telegram_node(
    node_id: str, chat_id: str, text: str, position: list | None = None
) -> dict:
    return {
        "id": node_id,
        "name": f"Telegram_{node_id}",
        "type": "n8n-nodes-base.telegram",
        "typeVersion": 1,
        "position": position or [650, 300],
        "parameters": {
            "chatId": chat_id,
            "text": text,
            "operation": "sendMessage",
        },
    }


def make_manual_trigger_node(position: list | None = None) -> dict:
    return {
        "id": "trigger",
        "name": "Manual Trigger",
        "type": "n8n-nodes-base.manualTrigger",
        "typeVersion": 1,
        "position": position or [50, 300],
        "parameters": {},
    }
