import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.models import NotificationChannel, NotificationStatus, TaskStatus


class TaskCreate(BaseModel):
    input: str = Field(..., min_length=1, max_length=2000, description="Natural language command")
    notification_channel: NotificationChannel | None = None
    notification_recipient: str | None = None


class TaskResponse(BaseModel):
    id: str
    user_input: str
    status: TaskStatus
    plan: dict | None = None
    workflow_id: str | None = None
    execution_id: str | None = None
    result: dict | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int


class NotificationResponse(BaseModel):
    id: str
    task_id: str
    channel: NotificationChannel
    recipient: str
    content: str
    status: NotificationStatus
    sent_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkflowStatusResponse(BaseModel):
    workflow_id: str
    execution_id: str | None = None
    status: str
    data: dict | None = None


class HealthResponse(BaseModel):
    status: str
    database: str
    n8n: str
