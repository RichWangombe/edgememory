import pytest
from edge_memory.services.hedera_client import get_hedera
from edge_memory.config import settings

@pytest.mark.asyncio
async def test_hedera_simulator():
    settings.hedera_enable = False
    settings.hedera_simulate = True
    h = await get_hedera()
    tx = await h.publish_receipt({"event":"store"})
    assert tx["tx_id"].startswith("sim-")
