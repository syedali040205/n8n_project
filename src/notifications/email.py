import aiosmtplib
import structlog
from email.message import EmailMessage

from src.config import settings

logger = structlog.get_logger()


async def send_email(to: str, subject: str, body: str) -> bool:
    """Send an email via SMTP."""
    if not settings.smtp_user or not settings.smtp_password:
        logger.warning("email_not_configured", to=to)
        return False

    message = EmailMessage()
    message["From"] = settings.email_from or settings.smtp_user
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user,
            password=settings.smtp_password,
            start_tls=True,
        )
        logger.info("email_sent", to=to, subject=subject)
        return True
    except Exception:
        logger.exception("email_send_failed", to=to)
        return False
