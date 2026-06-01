from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..db.models import Memory, Usage, Agent
from ..utils import compute_meta_hash
from .embedder import get_embedder
from .qdrant_client import upsert_vector
from .hedera_client import get_hedera
from ..config import settings
import asyncio
from datetime import datetime, timedelta
import uuid


async def store_memory(session: AsyncSession, agent_id: str, text: str, metadata: dict | None, ttl_seconds: int | None) -> dict:
    embedder = await get_embedder()
    vec = await embedder.embed_text(text)
    memory_id = str(uuid.uuid4())
    meta_hash = compute_meta_hash(text, metadata)
    created_at = datetime.utcnow()
    expires_at = created_at + timedelta(seconds=ttl_seconds) if ttl_seconds else None

    m = Memory(
        id=uuid.UUID(memory_id),
        agent_id=agent_id,
        text_hash=meta_hash,
        metadata_json=metadata or {},
        qdrant_id=memory_id,
        created_at=created_at,
        expires_at=expires_at,
        soft_deleted=False,
    )
    session.add(m)
    session.add(Usage(agent_id=agent_id, operation="remember", cost_units=1))
    await session.commit()

    upsert_vector(memory_id, agent_id, vec, metadata or {}, created_at.timestamp())

    hedera = await get_hedera()
    proof = {
        "event": "memory.store",
        "agent_id": agent_id,
        "memory_id": memory_id,
        "vector_ref": memory_id,
        "meta_hash": meta_hash,
        "ts": int(created_at.timestamp()),
    }

    async def submit_and_update():
        try:
            receipt = await hedera.publish_receipt(proof)
            m.hedera_tx_id = receipt.get("tx_id")
            m.hedera_topic_id = receipt.get("topic_id")
            m.hedera_meta_hash = meta_hash
            seq = receipt.get("sequence")
            if seq is not None:
                m.hedera_message_seq = int(seq)
            cts = receipt.get("consensus_ts")
            if cts is not None:
                from datetime import datetime
                if isinstance(cts, (int, float)):
                    m.hedera_consensus_timestamp = datetime.utcfromtimestamp(float(cts))
                else:
                    # assume datetime
                    m.hedera_consensus_timestamp = cts
            await session.commit()
        except Exception:
            # swallow; proof remains pending
            pass

    if settings.sync_store:
        await submit_and_update()
        proof_tx = m.hedera_tx_id
    else:
        try:
            asyncio.create_task(submit_and_update())
        except RuntimeError:
            # Fallback: run in a separate thread event loop
            import threading
            threading.Thread(target=lambda: asyncio.run(submit_and_update())).start()
        proof_tx = None

    return {"memory_id": memory_id, "stored_at": created_at.isoformat() + "Z", "proof_tx_id": proof_tx}
