from __future__ import annotations

from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .db.models import ApiKey
from .utils import api_key_hash, consteq
from .config import settings
import time
from typing import Dict, Tuple
from .db.session import get_session


_RATE_BUCKETS: Dict[str, Tuple[int, float]] = {}


class RateLimiter:
    def __init__(self, requests: int, window_seconds: int):
        self.requests = requests
        self.window_seconds = window_seconds

    def check(self, key: str) -> None:
        now = time.time()
        count, reset_at = _RATE_BUCKETS.get(key, (0, now + self.window_seconds))
        if now > reset_at:
            count = 0
            reset_at = now + self.window_seconds
        count += 1
        _RATE_BUCKETS[key] = (count, reset_at)
        if count > self.requests:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")


rate_limiter = RateLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds)


async def require_api_key(
    x_api_key: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> str:
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")

    rate_limiter.check(x_api_key)

    hashed = api_key_hash(x_api_key)
    stmt = select(ApiKey).where(ApiKey.key == hashed)
    res = await session.execute(stmt)
    row = res.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid API key")
    # constant-time verify already via hash equality; we still use consteq semantics to be safe
    if not consteq(row.key, hashed):
        raise HTTPException(status_code=401, detail="Invalid API key")
    return row.agent_id


async def create_api_key(session: AsyncSession, agent_id: str) -> str:
    import secrets
    raw = secrets.token_urlsafe(24)
    hashed = api_key_hash(raw)
    from .db.models import ApiKey
    ak = ApiKey(key=hashed, agent_id=agent_id, plan="demo")
    session.add(ak)
    await session.commit()
    return raw
