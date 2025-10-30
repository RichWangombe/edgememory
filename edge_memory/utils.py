from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def api_key_hash(key: str) -> str:
    return sha256_hex(key.encode("utf-8"))


def compute_meta_hash(text: str, metadata: dict | None) -> str:
    meta_sorted = json.dumps(metadata or {}, sort_keys=True, separators=(",", ":"))
    return sha256_hex((text + meta_sorted).encode("utf-8"))


def consteq(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)

