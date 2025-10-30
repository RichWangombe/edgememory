from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from ..config import settings
from typing import List, Dict, Any
import time

_q: QdrantClient | None = None


def get_qdrant() -> QdrantClient:
    global _q
    if _q is None:
        _q = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
        ensure_collection()
    return _q


def ensure_collection():
    q = _q or QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
    name = settings.qdrant_collection
    if name not in [c.name for c in q.get_collections().collections]:
        q.create_collection(
            collection_name=name,
            vectors_config=qmodels.VectorParams(size=384, distance=qmodels.Distance.COSINE),
            optimizers_config=qmodels.OptimizersConfigDiff(indexing_threshold=10000),
            hnsw_config=qmodels.HnswConfigDiff(m=16, ef_construct=128),
        )


def upsert_vector(memory_id: str, agent_id: str, vector: List[float], metadata: Dict[str, Any], created_at: float) -> str:
    q = get_qdrant()
    payload = {
        "agent_id": agent_id,
        "memory_id": memory_id,
        "created_at": created_at,
        "metadata": metadata or {},
        "soft_deleted": False,
    }
    r = q.upsert(
        collection_name=settings.qdrant_collection,
        points=[qmodels.PointStruct(id=memory_id, vector=vector, payload=payload)],
    )
    return str(r)


def search(agent_id: str, vector: List[float], top_k: int = 5):
    q = get_qdrant()
    flt = qmodels.Filter(must=[qmodels.FieldCondition(key="agent_id", match=qmodels.MatchValue(value=agent_id)), qmodels.FieldCondition(key="soft_deleted", match=qmodels.MatchValue(value=False))])
    res = q.search(collection_name=settings.qdrant_collection, query_vector=vector, limit=top_k, query_filter=flt, with_payload=True, with_vectors=False)
    return res


def soft_delete(memory_id: str):
    q = get_qdrant()
    q.set_payload(collection_name=settings.qdrant_collection, payload={"soft_deleted": True}, points=[memory_id])
