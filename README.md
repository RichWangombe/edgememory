# EdgeMemory — Memory-as-a-Service MVP

EdgeMemory provides persistent, verifiable semantic memory for AI agents.

- API: FastAPI
- Embeddings: sentence-transformers (CPU-first), optional ONNX/llama.cpp fallback
- Vector DB: Qdrant
- Cache: Redis
- Metadata + Billing: Postgres
- Hedera HCS: testnet pseudocode with local simulator
- Billing: Stripe usage webhook stub
- SDKs: Python and JS

## Quickstart (local with Docker Compose)

1. Copy env

```
cp .env.example .env
```

2. Start stack

```
docker compose up --build -d
```

3. Seed demo data (creates a demo agent, API key, and memories)

```
docker compose exec app python -m edge_memory.scripts.seed
```

4. Warm up model (optional to avoid cold-start)

```
curl -s http://localhost:8000/warmup
```

5. Demo flows

- Health:
```
curl -s http://localhost:8000/healthz
```

- Remember:
```
API_KEY=$(docker compose exec -T app python - << 'PY'
import os
print(open('/tmp/demo_api_key.txt').read().strip())
PY
)

curl -s -X POST http://localhost:8000/v1/remember \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "agent_id": "demo-agent",
    "text": "The Eiffel Tower is in Paris.",
    "metadata": {"source":"demo"}
  }'
```

- Recall:
```
curl -s -X POST http://localhost:8000/v1/recall \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{
    "agent_id": "demo-agent",
    "query": "Where is the Eiffel Tower?",
    "top_k": 5,
    "recency_weight": 0.15
  }'
```

- Verify Hedera receipt (simulated by default):
```
curl -s "http://localhost:8000/v1/memories?agent_id=demo-agent&limit=5"
```

See demo_script.md for a 3-minute narrated run-through.

## Developer

- Code: edge_memory/
- SDKs: sdk/python, sdk/js
- Tests: tests/
- CI: .github/workflows/ci.yml
- Infra k8s: infra/k8s

Run tests locally:

```
docker compose exec app pytest -q
```

Format/lint:

```
docker compose exec app ruff check .
docker compose exec app black --check .
```

### Env

See .env.example for configuration. Important flags:
- SYNC_STORE: true|false to control sync vs async store pipeline.
- HEDERA_ENABLE: false by default; set true with testnet creds to publish receipts.

### Evolving to DePIN

- Introduce provider nodes that attest to storage and availability.
- Add on-chain provider attestation and optional staking hooks (HTS/hedera token). Places marked in code where hooks would be inserted.

### Security defaults

- API key auth with constant-time check; keys stored hashed
- Rate limiting per key
- Input validation and max text length enforced
- CORS configurable

### Performance

- Model preloading via /warmup
- Embedding cache in Redis by text hash
- Qdrant HNSW index

