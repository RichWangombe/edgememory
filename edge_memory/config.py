from pydantic import BaseModel, ConfigDict, Field
import os


class Settings(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    app_host: str = Field(default=os.getenv("APP_HOST", "0.0.0.0"))
    app_port: int = Field(default=int(os.getenv("APP_PORT", "8000")))
    log_level: str = Field(default=os.getenv("LOG_LEVEL", "INFO"))
    cors_allow_origins: str = Field(default=os.getenv("CORS_ALLOW_ORIGINS", "*"))

    database_url: str = Field(default=os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@postgres:5432/edgememory"))
    redis_url: str = Field(default=os.getenv("REDIS_URL", "redis://redis:6379/0"))
    qdrant_url: str = Field(default=os.getenv("QDRANT_URL", "http://qdrant:6333"))
    qdrant_api_key: str | None = Field(default=os.getenv("QDRANT_API_KEY"))
    qdrant_collection: str = Field(default=os.getenv("QDRANT_COLLECTION", "edgememory_vectors"))

    embedding_provider: str = Field(default=os.getenv("EMBEDDING_PROVIDER", "sbert"))
    model_name: str = Field(default=os.getenv("MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"))
    embed_cache_ttl_seconds: int = Field(default=int(os.getenv("EMBED_CACHE_TTL_SECONDS", "604800")))
    max_text_length: int = Field(default=int(os.getenv("MAX_TEXT_LENGTH", "4000")))

    hedera_enable: bool = Field(default=os.getenv("HEDERA_ENABLE", "false").lower() == "true")
    hedera_network: str = Field(default=os.getenv("HEDERA_NETWORK", "testnet"))
    hedera_account_id: str | None = Field(default=os.getenv("HEDERA_ACCOUNT_ID"))
    hedera_private_key: str | None = Field(default=os.getenv("HEDERA_PRIVATE_KEY"))
    hedera_topic_id: str | None = Field(default=os.getenv("HEDERA_TOPIC_ID"))
    hedera_mirror_node: str = Field(default=os.getenv("HEDERA_MIRROR_NODE", "https://testnet.mirrornode.hedera.com"))
    hedera_simulate: bool = Field(default=os.getenv("EDGE_SIMULATE_HEDERA", "false").lower() == "true")

    stripe_secret_key: str | None = Field(default=os.getenv("STRIPE_SECRET_KEY"))
    stripe_webhook_secret: str | None = Field(default=os.getenv("STRIPE_WEBHOOK_SECRET"))

    sync_store: bool = Field(default=os.getenv("SYNC_STORE", "true").lower() == "true")
    enable_admin: bool = Field(default=os.getenv("ENABLE_ADMIN", "true").lower() == "true")

    rate_limit_requests: int = Field(default=int(os.getenv("RATE_LIMIT_REQUESTS", "60")))
    rate_limit_window_seconds: int = Field(default=int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")))

    demo_agent_id: str = Field(default=os.getenv("DEMO_AGENT_ID", "demo-agent"))
    demo_api_key_out: str = Field(default=os.getenv("DEMO_API_KEY_OUT", "/tmp/demo_api_key.txt"))


settings = Settings()
