from __future__ import annotations

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, DateTime, Boolean, ForeignKey, Text, JSON
from sqlalchemy import BigInteger
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from .session import Base


class Agent(Base):
    __tablename__ = "agents"
    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    owner_contact: Mapped[str | None] = mapped_column(String(255))


class Memory(Base):
    __tablename__ = "memories"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[str] = mapped_column(String(128), ForeignKey("agents.id"), index=True, nullable=False)
    text_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    qdrant_id: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    soft_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hedera_tx_id: Mapped[str | None] = mapped_column(String(128))
    hedera_topic_id: Mapped[str | None] = mapped_column(String(128))
    hedera_message_seq: Mapped[int | None] = mapped_column(BigInteger)
    hedera_consensus_timestamp: Mapped[datetime | None] = mapped_column(DateTime)
    hedera_meta_hash: Mapped[str | None] = mapped_column(String(64))


class Usage(Base):
    __tablename__ = "usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str] = mapped_column(String(128), ForeignKey("agents.id"), index=True, nullable=False)
    operation: Mapped[str] = mapped_column(String(64), nullable=False)
    cost_units: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ApiKey(Base):
    __tablename__ = "api_keys"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)  # store sha256 of key
    agent_id: Mapped[str] = mapped_column(String(128), ForeignKey("agents.id"), index=True, nullable=False)
    plan: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
