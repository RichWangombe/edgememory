class EdgeMemory {
  constructor(apiKey, baseUrl = "http://localhost:8000") {
    this.apiKey = apiKey;
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }
  async _request(method, path, body) {
    const headers = { "x-api-key": this.apiKey };
    if (body) headers["Content-Type"] = "application/json";
    const res = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  }
  remember(agentId, text, metadata = null, ttlSeconds = null) {
    return this._request("POST", "/v1/remember", { agent_id: agentId, text, metadata, ttl_seconds: ttlSeconds });
  }
  recall(agentId, query, topK = 5, recencyWeight = 0.0) {
    return this._request("POST", "/v1/recall", { agent_id: agentId, query, top_k: topK, recency_weight: recencyWeight });
  }
  listMemories(agentId, limit = 20) {
    return this._request("GET", `/v1/memories?agent_id=${agentId}&limit=${limit}`);
  }
}

module.exports = { EdgeMemory };
