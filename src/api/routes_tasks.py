import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import verify_api_key
from src.database import get_db
from src.models import Task, TaskStatus
from src.schemas import TaskCreate, TaskListResponse, TaskResponse

router = APIRouter(prefix="/api/tasks", tags=["tasks"], dependencies=[Depends(verify_api_key)])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    body: TaskCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> Task:
    task = Task(user_input=body.input, status=TaskStatus.PENDING)
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Trigger background processing
    from src.worker import process_task

    background_tasks.add_task(
        process_task,
        task_id=task.id,
        notification_channel=body.notification_channel,
        notification_recipient=body.notification_recipient,
    )
    return task


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
) -> dict:
    count_result = await db.execute(select(func.count(Task.id)))
    total = count_result.scalar_one()

    result = await db.execute(
        select(Task).order_by(Task.created_at.desc()).offset(skip).limit(limit)
    )
    tasks = result.scalars().all()
    return {"tasks": tasks, "total": total}


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
) -> Task:
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task
