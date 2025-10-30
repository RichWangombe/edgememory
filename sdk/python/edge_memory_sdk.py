import time
import json
import requests

class EdgeMemory:
    def __init__(self, api_key: str, base_url: str = "http://localhost:8000"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, **kwargs):
        headers = kwargs.pop("headers", {})
        headers["x-api-key"] = self.api_key
        url = f"{self.base_url}{path}"
        backoff = 0.5
        for _ in range(5):
            resp = requests.request(method, url, headers=headers, timeout=30, **kwargs)
            if resp.status_code >= 500:
                time.sleep(backoff)
                backoff = min(4.0, backoff * 2)
                continue
            return resp
        return resp

    def remember(self, agent_id: str, text: str, metadata: dict | None = None, ttl_seconds: int | None = None):
        body = {"agent_id": agent_id, "text": text, "metadata": metadata, "ttl_seconds": ttl_seconds}
        return self._request("POST", "/v1/remember", json=body).json()

    def recall(self, agent_id: str, query: str, top_k: int = 5, recency_weight: float = 0.0):
        body = {"agent_id": agent_id, "query": query, "top_k": top_k, "recency_weight": recency_weight}
        return self._request("POST", "/v1/recall", json=body).json()

    def list_memories(self, agent_id: str, limit: int = 20):
        return self._request("GET", f"/v1/memories?agent_id={agent_id}&limit={limit}").json()
