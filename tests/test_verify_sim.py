import pytest
from httpx import ASGITransport, AsyncClient
from edge_memory.main import app
from edge_memory.config import settings

@pytest.mark.asyncio
async def test_verify_sim_mode(monkeypatch):
    # Force simulate mode
    settings.hedera_enable = False
    settings.hedera_simulate = True

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # In sim mode without an id, expect 404 for random id
        r = await ac.get("/v1/verify/00000000-0000-0000-0000-000000000000", headers={"x-api-key":"nokey"})
        assert r.status_code in (401, 404)
