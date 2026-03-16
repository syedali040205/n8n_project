import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.database import get_db
from src.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    # Check database
    db_status = "healthy"
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    # Check n8n
    n8n_status = "healthy"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.n8n_base_url}/healthz")
            if resp.status_code != 200:
                n8n_status = "unhealthy"
    except Exception:
        n8n_status = "unreachable"

    overall = "healthy" if db_status == "healthy" and n8n_status == "healthy" else "degraded"
    return HealthResponse(status=overall, database=db_status, n8n=n8n_status)
