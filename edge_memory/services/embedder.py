from __future__ import annotations

import asyncio
from typing import List
from ..config import settings
from .redis_cache import get_redis
from ..utils import sha256_hex

_model = None
_lock = asyncio.Lock()


def _load_model_sync():
    global _model
    from sentence_transformers import SentenceTransformer
    _model = SentenceTransformer(settings.model_name, device="cpu")


class Embedder:
    async def embed_text(self, text: str) -> List[float]:
        if len(text) > settings.max_text_length:
            text = text[: settings.max_text_length]
        cache = await get_redis()
        key = f"embed:{settings.model_name}:{sha256_hex(text.encode('utf-8'))}"
        cached = await cache.get(key)
        if cached:
            import json
            return json.loads(cached)
        # Ensure model loaded
        if _model is None:
            async with _lock:
                if _model is None:
                    loop = asyncio.get_running_loop()
                    await loop.run_in_executor(None, _load_model_sync)
        # Encode in thread to avoid blocking loop
        def _encode():
            return _model.encode(text, normalize_embeddings=True).tolist()
        vec = await asyncio.get_running_loop().run_in_executor(None, _encode)
        import json
        await cache.set(key, json.dumps(vec), ex=settings.embed_cache_ttl_seconds)
        return vec


_embedder: Embedder | None = None


async def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder
