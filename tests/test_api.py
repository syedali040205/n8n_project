from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

API_KEY = "test-api-key"
HEADERS = {"X-API-Key": API_KEY}


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("healthy", "degraded")


@pytest.mark.asyncio
async def test_create_task_unauthorized(client: AsyncClient):
    resp = await client.post("/api/tasks", json={"input": "test"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_create_task(client: AsyncClient):
    with patch("src.worker.process_task", new_callable=AsyncMock):
        resp = await client.post(
            "/api/tasks",
            json={"input": "Find latest AI news"},
            headers=HEADERS,
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["user_input"] == "Find latest AI news"
        assert data["status"] == "pending"
        assert "id" in data


@pytest.mark.asyncio
async def test_list_tasks(client: AsyncClient):
    with patch("src.worker.process_task", new_callable=AsyncMock):
        await client.post(
            "/api/tasks",
            json={"input": "Task 1"},
            headers=HEADERS,
        )
        await client.post(
            "/api/tasks",
            json={"input": "Task 2"},
            headers=HEADERS,
        )

    resp = await client.get("/api/tasks", headers=HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert len(data["tasks"]) == 2


@pytest.mark.asyncio
async def test_get_task_not_found(client: AsyncClient):
    resp = await client.get(
        "/api/tasks/00000000-0000-0000-0000-000000000000",
        headers=HEADERS,
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_input_validation(client: AsyncClient):
    resp = await client.post(
        "/api/tasks",
        json={"input": ""},
        headers=HEADERS,
    )
    assert resp.status_code == 422
