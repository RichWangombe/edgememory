from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uuid
from datetime import datetime
import json

from ..db.session import get_session
from ..auth import require_api_key
from ..db.models import Memory
from ..services.embedder import get_embedder
from ..services.qdrant_client import search, soft_delete
from ..services.memory_service import store_memory
from ..services.hedera_client import get_hedera
from ..config import settings

router = APIRouter()


class RememberBody(BaseModel):
    agent_id: str
    text: str
    metadata: dict[str, Any] | None = None
    ttl_seconds: int | None = None


@router.post("/v1/remember")
async def remember(body: RememberBody, session: AsyncSession = Depends(get_session), agent_id_auth: str = Depends(require_api_key)):
    if body.agent_id != agent_id_auth:
        raise HTTPException(status_code=403, detail="API key not authorized for agent")
    result = await store_memory(session, body.agent_id, body.text, body.metadata, body.ttl_seconds)
    return result


class RecallBody(BaseModel):
    agent_id: str
    query: str
    top_k: int = Field(default=5, ge=1, le=50)
    recency_weight: float = Field(default=0.0, ge=0.0, le=1.0)


@router.post("/v1/recall")
async def recall(body: RecallBody, session: AsyncSession = Depends(get_session), agent_id_auth: str = Depends(require_api_key)):
    if body.agent_id != agent_id_auth:
        raise HTTPException(status_code=403, detail="API key not authorized for agent")
    embedder = await get_embedder()
    vec = await embedder.embed_text(body.query)
    qres = search(body.agent_id, vec, top_k=body.top_k)

    # recency boost
    now_ts = datetime.utcnow().timestamp()
    items = []
    for p in qres:
        payload = p.payload
        created = float(payload.get("created_at", now_ts))
        age = max(0.0, now_ts - created)
        recency = 1.0 / (1.0 + age / (60 * 60 * 24))  # ~1 day half-life-ish
        sim = float(p.score)
        score = sim * (1.0 - body.recency_weight) + recency * body.recency_weight
        items.append({
            "memory_id": payload.get("memory_id"),
            "agent_id": payload.get("agent_id"),
            "metadata": payload.get("metadata", {}),
            "created_at": datetime.utcfromtimestamp(created).isoformat() + "Z",
            "score": score,
            "proof_tx_id": None,
        })

    # fetch metadata from DB to include hedera ids when available
    mem_ids = [i["memory_id"] for i in items]
    if mem_ids:
        ids = []
        for mid in mem_ids:
            try:
                ids.append(uuid.UUID(mid))
            except Exception:
                continue
        stmt = select(Memory).where(Memory.id.in_(ids))
        res = await session.execute(stmt)
        by_id = {str(m.id): m for m in res.scalars().all()}
        for it in items:
            m = by_id.get(it["memory_id"]) 
            if m:
                it["proof_tx_id"] = m.hedera_tx_id

    items.sort(key=lambda x: x["score"], reverse=True)
    return {"results": items}


@router.get("/v1/memories")
async def list_memories(agent_id: str, limit: int = 20, session: AsyncSession = Depends(get_session), agent_id_auth: str = Depends(require_api_key)):
    if agent_id != agent_id_auth:
        raise HTTPException(status_code=403, detail="API key not authorized for agent")
    stmt = select(Memory).where(Memory.agent_id == agent_id, Memory.soft_deleted == False).order_by(Memory.created_at.desc()).limit(limit)
    res = await session.execute(stmt)
    out = []
    for m in res.scalars().all():
        out.append({
            "memory_id": str(m.id),
            "agent_id": m.agent_id,
            "metadata": m.metadata_json or {},
            "created_at": m.created_at.isoformat() + "Z",
            "proof_tx_id": m.hedera_tx_id,
        })
    return {"memories": out}


@router.delete("/v1/memory/{memory_id}")
async def delete_memory(memory_id: str, session: AsyncSession = Depends(get_session), agent_id_auth: str = Depends(require_api_key)):
    from sqlalchemy import select
    try:
        mid = uuid.UUID(memory_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Not found")
    res = await session.execute(select(Memory).where(Memory.id == mid))
    m = res.scalar_one_or_none()
    if not m:
        raise HTTPException(status_code=404, detail="Not found")
    if m.agent_id != agent_id_auth:
        raise HTTPException(status_code=403, detail="Not authorized")
    m.soft_deleted = True
    await session.commit()
    soft_delete(memory_id)
    # Hedera tombstone could be emitted here similarly
    return {"deleted": True}


@router.get("/v1/verify/{memory_id}")
async def verify_memory(memory_id: str, session: AsyncSession = Depends(get_session), agent_id_auth: str = Depends(require_api_key)):
    try:
        mid = uuid.UUID(memory_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Not found")
    res = await session.execute(select(Memory).where(Memory.id == mid))
    m = res.scalar_one_or_none()
    if not m:
        raise HTTPException(status_code=404, detail="Not found")
    if m.agent_id != agent_id_auth:
        raise HTTPException(status_code=403, detail="Not authorized")

    hedera = await get_hedera()
    mode = "simulate" if hedera.simulate else "hedera"
    verified = False
    mirror_link = None
    if mode == "simulate":
        # In simulate mode, we cannot query mirror; treat as not verifiable
        return {
            "verified": False,
            "mode": mode,
            "topic_id": m.hedera_topic_id,
            "meta_hash": m.hedera_meta_hash,
            "consensus_ts": m.hedera_consensus_timestamp.isoformat() + "Z" if m.hedera_consensus_timestamp else None,
        }

    if not m.hedera_topic_id or not (m.hedera_consensus_timestamp or m.hedera_message_seq):
        return {"verified": False, "mode": mode, "reason": "No on-chain proof recorded"}

    since_ts = m.hedera_consensus_timestamp.timestamp() if m.hedera_consensus_timestamp else None
    msgs = await hedera.mirror_fetch_messages(m.hedera_topic_id, since_ts=since_ts)
    for msg in msgs:
        try:
            payload = json.loads(msg.get("raw") or "{}")
        except Exception:
            payload = {}
        if payload.get("meta_hash") == m.hedera_meta_hash and payload.get("memory_id") == str(m.id):
            verified = True
            mirror_link = f"{settings.hedera_mirror_node}/api/v1/topics/{m.hedera_topic_id}/messages?timestamp={msg.get('timestamp')}"
            break
    return {
        "verified": verified,
        "mode": mode,
        "topic_id": m.hedera_topic_id,
        "meta_hash": m.hedera_meta_hash,
        "consensus_ts": m.hedera_consensus_timestamp.isoformat() + "Z" if m.hedera_consensus_timestamp else None,
        "mirror_link": mirror_link,
    }


class BatchRememberBody(BaseModel):
    items: List[RememberBody]


@router.post("/v1/batch/remember")
async def batch_remember(body: BatchRememberBody, session: AsyncSession = Depends(get_session), agent_id_auth: str = Depends(require_api_key)):
    results = []
    for it in body.items:
        if it.agent_id != agent_id_auth:
            raise HTTPException(status_code=403, detail="API key not authorized for agent")
        r = await store_memory(session, it.agent_id, it.text, it.metadata, it.ttl_seconds)
        results.append(r)
    return {"results": results}
