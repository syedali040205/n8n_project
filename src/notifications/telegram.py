import httpx
import structlog

from src.config import settings

logger = structlog.get_logger()

TELEGRAM_API = "https://api.telegram.org"


async def send_telegram_message(chat_id: str, text: str) -> bool:
    """Send a message via Telegram Bot API."""
    if not settings.telegram_bot_token:
        logger.warning("telegram_not_configured")
        return False

    url = f"{TELEGRAM_API}/bot{settings.telegram_bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            logger.info("telegram_message_sent", chat_id=chat_id)
            return True
    except Exception:
        logger.exception("telegram_send_failed", chat_id=chat_id)
        return False
