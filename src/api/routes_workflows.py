from fastapi import APIRouter, Depends, HTTPException, status

from src.auth import verify_api_key
from src.n8n.client import N8NClient
from src.schemas import WorkflowStatusResponse

router = APIRouter(
    prefix="/api/workflows", tags=["workflows"], dependencies=[Depends(verify_api_key)]
)


@router.get("/{execution_id}/status", response_model=WorkflowStatusResponse)
async def get_workflow_status(execution_id: str) -> WorkflowStatusResponse:
    client = N8NClient()
    try:
        execution = await client.get_execution(execution_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch execution status from n8n: {e}",
        ) from e

    return WorkflowStatusResponse(
        workflow_id=execution.get("workflowId", ""),
        execution_id=execution_id,
        status=execution.get("status", "unknown"),
        data=execution.get("data"),
    )
