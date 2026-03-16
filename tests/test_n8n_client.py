from unittest.mock import AsyncMock, patch

import pytest

from src.n8n.client import N8NClient


@pytest.mark.asyncio
async def test_health_check_success():
    client = N8NClient()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_get.return_value = mock_resp
        result = await client.health_check()
        assert result is True


@pytest.mark.asyncio
async def test_health_check_failure():
    client = N8NClient()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=Exception("timeout")):
        result = await client.health_check()
        assert result is False
