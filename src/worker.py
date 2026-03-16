"""Background task processor — orchestrates the full pipeline."""

import uuid
from datetime import datetime, timezone

import structlog
from sqlalchemy import select

from src.agent.planner import plan_task
from src.agent.workflow_builder import plan_to_n8n_workflow
from src.database import async_session
from src.models import (
    Notification,
    NotificationChannel,
    NotificationStatus,
    Task,
    TaskStatus,
)
from src.n8n.client import N8NClient
from src.notifications.email import send_email
from src.notifications.telegram import send_telegram_message

logger = structlog.get_logger()


async def process_task(
    task_id: str,
    notification_channel: str | None = None,
    notification_recipient: str | None = None,
) -> None:
    """Full pipeline: plan → build workflow → execute → notify."""
    async with async_session() as db:
        result = await db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            logger.error("task_not_found", task_id=str(task_id))
            return

        try:
            # Step 1: Plan
            task.status = TaskStatus.PLANNING
            await db.commit()
            logger.info("task_planning", task_id=str(task_id))

            plan = await plan_task(task.user_input)
            task.plan = plan
            await db.commit()

            # Step 2: Build n8n workflow
            task.status = TaskStatus.EXECUTING
            await db.commit()
            logger.info("task_executing", task_id=str(task_id))

            workflow_def = plan_to_n8n_workflow(
                plan,
                notification_channel=notification_channel,
                notification_recipient=notification_recipient,
            )

            # Step 3: Create and execute in n8n
            n8n = N8NClient()
            created = await n8n.create_workflow(workflow_def)
            workflow_id = created.get("id", "")
            task.workflow_id = workflow_id

            await n8n.activate_workflow(workflow_id)
            execution = await n8n.execute_workflow(workflow_id)
            execution_id = execution.get("id", execution.get("executionId", ""))
            task.execution_id = str(execution_id)
            task.result = {"execution": execution, "plan": plan}
            task.status = TaskStatus.COMPLETED
            await db.commit()

            # Step 4: Send notification
            if notification_channel and notification_recipient:
                await _send_notification(
                    db, task, notification_channel, notification_recipient, plan
                )

            logger.info("task_completed", task_id=str(task_id), workflow_id=workflow_id)

        except Exception as e:
            logger.exception("task_failed", task_id=str(task_id))
            task.status = TaskStatus.FAILED
            task.error = str(e)
            await db.commit()


async def _send_notification(
    db, task: Task, channel: str, recipient: str, plan: dict
) -> None:
    """Send a notification and record it in the database."""
    summary = plan.get("task_summary", task.user_input)
    steps = plan.get("steps", [])
    step_list = "\n".join(f"  {s['step_number']}. {s['description']}" for s in steps)
    content = f"Task completed!\n\nSummary: {summary}\n\nSteps executed:\n{step_list}"

    notification = Notification(
        task_id=task.id,
        channel=NotificationChannel(channel),
        recipient=recipient,
        content=content,
        status=NotificationStatus.PENDING,
    )
    db.add(notification)
    await db.commit()

    success = False
    if channel == "email":
        success = await send_email(recipient, f"[Agent] {summary}", content)
    elif channel == "telegram":
        success = await send_telegram_message(recipient, content)

    notification.status = NotificationStatus.SENT if success else NotificationStatus.FAILED
    if success:
        notification.sent_at = datetime.now(timezone.utc)
    await db.commit()
