import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from edge_memory.main import app
from edge_memory.db.session import init_engine, init_db, get_session
from edge_memory.db.models import Agent, ApiKey
from edge_memory.utils import api_key_hash

@pytest.mark.asyncio
async def test_remember_recall(monkeypatch):
    # init test db (sqlite in-memory)
    await init_engine("sqlite+aiosqlite:///:memory:")
    await init_db()

    # create agent and api key
    async for session in get_session():
        s: AsyncSession = session
        s.add(Agent(id="test-agent", name="Test", owner_contact="t@example.com"))
        await s.commit()
        s.add(ApiKey(key=api_key_hash("k"), agent_id="test-agent", plan="test"))
        await s.commit()
        break

    # mock embedder and qdrant
    class DummyEmbedder:
        async def embed_text(self, text: str):
            return [0.0] * 384
    async def fake_get_embedder():
        return DummyEmbedder()
    monkeypatch.setattr("edge_memory.services.embedder.get_embedder", fake_get_embedder)

    def fake_upsert_vector(*args, **kwargs):
        return "ok"
    def fake_search(agent_id, vector, top_k=5):
        class P:
            def __init__(self):
                self.payload = {"agent_id": agent_id, "memory_id": "m1", "created_at": 0, "metadata": {}}
                self.score = 0.9
        return [P()]
    monkeypatch.setattr("edge_memory.services.memory_service.get_embedder", fake_get_embedder)
    monkeypatch.setattr("edge_memory.services.memory_service.upsert_vector", fake_upsert_vector)
    monkeypatch.setattr("edge_memory.routes.remember.get_embedder", fake_get_embedder)
    monkeypatch.setattr("edge_memory.routes.remember.search", fake_search)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        resp = await ac.post("/v1/remember", headers={"x-api-key":"k"}, json={
            "agent_id":"test-agent", "text":"hello", "metadata": {"a":1}
        })
        assert resp.status_code == 200
        mem_id = resp.json()["memory_id"]

        r2 = await ac.post("/v1/recall", headers={"x-api-key":"k"}, json={
            "agent_id":"test-agent", "query":"hello", "top_k": 3
        })
        assert r2.status_code == 200
        data = r2.json()
        assert "results" in data
