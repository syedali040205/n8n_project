import structlog
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.config import settings

logger = structlog.get_logger()


class N8NClient:
    def __init__(self) -> None:
        self.base_url = settings.n8n_base_url.rstrip("/")
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if settings.n8n_api_key:
            self.headers["X-N8N-API-KEY"] = settings.n8n_api_key

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=f"{self.base_url}/api/v1",
            headers=self.headers,
            timeout=30.0,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def create_workflow(self, workflow_data: dict) -> dict:
        async with self._client() as client:
            resp = await client.post("/workflows", json=workflow_data)
            resp.raise_for_status()
            result = resp.json()
            logger.info("n8n_workflow_created", workflow_id=result.get("id"))
            return result

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def activate_workflow(self, workflow_id: str) -> dict:
        async with self._client() as client:
            resp = await client.patch(f"/workflows/{workflow_id}", json={"active": True})
            resp.raise_for_status()
            return resp.json()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def execute_workflow(self, workflow_id: str) -> dict:
        async with self._client() as client:
            resp = await client.post(f"/workflows/{workflow_id}/run", json={})
            resp.raise_for_status()
            result = resp.json()
            logger.info("n8n_workflow_executed", workflow_id=workflow_id, execution=result)
            return result

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def get_execution(self, execution_id: str) -> dict:
        async with self._client() as client:
            resp = await client.get(f"/executions/{execution_id}")
            resp.raise_for_status()
            return resp.json()

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/healthz")
                return resp.status_code == 200
        except Exception:
            return False
