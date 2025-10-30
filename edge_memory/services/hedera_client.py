from __future__ import annotations

import uuid
import json
import time
import base64
import logging
import requests
from typing import Any, Dict
from ..config import settings

logger = logging.getLogger("edge_memory.hedera")


class HederaClient:
    def __init__(self):
        self.enabled = settings.hedera_enable
        self.simulate = settings.hedera_simulate or not self.enabled
        self.topic_id = settings.hedera_topic_id
        self.mirror_url = settings.hedera_mirror_node
        self._client = None
        if not self.simulate and self.enabled:
            try:
                from hedera import Client, PrivateKey  # type: ignore
                self._client = Client.for_testnet()
                pk = PrivateKey.fromString(settings.hedera_private_key)
                self._client.setOperator(settings.hedera_account_id, pk)
            except Exception as e:
                logger.exception("Failed to init Hedera client, falling back to simulate: %s", e)
                self.simulate = True

    def canonical_json(self, obj: Dict[str, Any]) -> str:
        return json.dumps(obj, sort_keys=True, separators=(",", ":"))

    def canonical(self, obj: Dict[str, Any]) -> bytes:
        return self.canonical_json(obj).encode("utf-8")

    def meta_hash(self, payload: Dict[str, Any]) -> str:
        import hashlib
        return hashlib.sha256(self.canonical_json(payload).encode("utf-8")).hexdigest()

    async def publish_receipt(self, payload: dict) -> dict:
        if self.simulate:
            now = time.time()
            return {
                "tx_id": f"sim-{uuid.uuid4()}",
                "topic_id": self.topic_id or "sim-topic",
                "consensus_ts": now,
                "sequence": int(now * 1000),
            }
        # Real submit
        if not self.topic_id:
            # Could create a topic here; for MVP require it from env
            raise RuntimeError("HEDERA_TOPIC_ID not set")
        from hedera import TopicMessageSubmitTransaction, ConsensusTopicId  # type: ignore
        submit = TopicMessageSubmitTransaction() \
            .setTopicId(ConsensusTopicId.fromString(self.topic_id)) \
            .setMessage(self.canonical(payload)) \
            .execute(self._client)
        receipt = submit.getReceipt(self._client)
        # Some SDK versions expose consensusTimestamp directly
        consensus_ts = None
        try:
            ct = getattr(receipt, "consensusTimestamp", None)
            if ct:
                consensus_ts = ct.toDate()
        except Exception:
            pass
        return {
            "tx_id": str(getattr(receipt, "transactionId", uuid.uuid4())),
            "topic_id": self.topic_id,
            "consensus_ts": consensus_ts,
            "sequence": None,
        }

    async def mirror_fetch_messages(self, topic_id: str, since_ts: float | None = None):
        if self.simulate:
            return []
        url = f"{self.mirror_url}/api/v1/topics/{topic_id}/messages"
        params = {}
        if since_ts:
            # time format seconds.nanoseconds; we use gt filter window
            params["timestamp"] = f"gt:{since_ts - 5}"
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        out = []
        for m in data.get("messages", []):
            msg_b64 = m.get("message")
            try:
                raw = base64.b64decode(msg_b64 or b"").decode("utf-8")
            except Exception:
                raw = ""
            out.append({
                "raw": raw,
                "timestamp": m.get("consensus_timestamp"),
                "sequence": m.get("sequence_number"),
            })
        return out

    # Compatibility wrapper with artifact naming
    def submit_memory_receipt(self, memory_id: str, agent_id: str, meta_hash: str, extra: Dict[str, Any] | None = None) -> Dict[str, Any]:
        payload = {
            "event": "memory.store",
            "memory_id": memory_id,
            "agent_id": agent_id,
            "meta_hash": meta_hash,
            "ts": int(time.time()),
        }
        if extra:
            payload["extra"] = extra
        # Use synchronous call style for compatibility
        # Our publish_receipt is async, so run a short loop
        import asyncio
        loop = None
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            # schedule and wait
            return loop.run_until_complete(self.publish_receipt(payload))  # type: ignore
        else:
            return asyncio.run(self.publish_receipt(payload))  # type: ignore

    def fetch_messages_by_time(self, topic_id: str, consensus_ts_iso: str):
        # Mirror wrapper; convert ISO ts to numeric if needed
        try:
            from datetime import datetime
            ts = datetime.fromisoformat(consensus_ts_iso.replace("Z", "")).timestamp()
        except Exception:
            ts = None
        # Our mirror method expects seconds (float)
        import asyncio
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop and loop.is_running():
            return loop.run_until_complete(self.mirror_fetch_messages(topic_id, since_ts=ts))  # type: ignore
        else:
            return asyncio.run(self.mirror_fetch_messages(topic_id, since_ts=ts))  # type: ignore


_client: HederaClient | None = None


async def get_hedera() -> HederaClient:
    global _client
    if _client is None:
        _client = HederaClient()
    return _client
