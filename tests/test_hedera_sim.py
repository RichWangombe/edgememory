import pytest
import asyncio
from edge_memory.services.hedera_client import get_hedera
from edge_memory.config import settings

@pytest.mark.asyncio
async def test_hedera_simulator():
    settings.hedera_enable = False
    h = await get_hedera()
    tx = await h.publish_receipt({"event":"store"})
    assert tx.startswith("sim-")
