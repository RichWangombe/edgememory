from __future__ import annotations

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
import asyncio

_engine: AsyncEngine | None = None
SessionLocal: async_sessionmaker[AsyncSession] | None = None
Base = declarative_base()


async def init_engine(database_url: str) -> None:
    global _engine, SessionLocal
    if _engine is None:
        _engine = create_async_engine(database_url, pool_pre_ping=True, future=True)
        SessionLocal = async_sessionmaker(bind=_engine, expire_on_commit=False, autoflush=False, autocommit=False)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    if SessionLocal is None:
        raise RuntimeError("DB engine not initialized")
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    # Import models to register metadata
    from . import models  # noqa: F401

    if _engine is None:
        raise RuntimeError("DB engine not initialized")
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
