from __future__ import annotations

import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..db.session import init_engine, init_db, get_session
from ..db.models import Agent, ApiKey
from ..auth import create_api_key
from ..config import settings
from ..services.memory_service import store_memory


async def _seed():
    await init_engine(settings.database_url)
    await init_db()
    async for session in get_session():
        s: AsyncSession = session
        # ensure agent
        res = await s.execute(select(Agent).where(Agent.id == settings.demo_agent_id))
        agent = res.scalar_one_or_none()
        if not agent:
            agent = Agent(id=settings.demo_agent_id, name="Demo Agent", owner_contact="demo@example.com")
            s.add(agent)
            await s.commit()
        # ensure api key
        res = await s.execute(select(ApiKey).where(ApiKey.agent_id == settings.demo_agent_id))
        k = res.scalar_one_or_none()
        if not k:
            raw = await create_api_key(s, settings.demo_agent_id)
            with open(settings.demo_api_key_out, "w") as f:
                f.write(raw)
        # seed memories
        samples = [
            ("The Eiffel Tower is in Paris.", {"source": "seed"}),
            ("The Colosseum is in Rome.", {"source": "seed"}),
            ("Mount Fuji is in Japan.", {"source": "seed"}),
        ]
        for text, meta in samples:
            await store_memory(s, settings.demo_agent_id, text, meta, None)
        print("Seed complete. API key saved to:", settings.demo_api_key_out)
        break


def main():
    asyncio.run(_seed())


if __name__ == "__main__":
    main()
