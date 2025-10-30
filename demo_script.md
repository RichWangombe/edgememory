# EdgeMemory 3-minute Demo Script

1. Start services
```
docker compose up --build -d
```

2. Seed demo agent, API key, and sample memories
```
docker compose exec app python -m edge_memory.scripts.seed
API_KEY=$(docker compose exec -T app python - << 'PY'
print(open('/tmp/demo_api_key.txt').read().strip())
PY
)
```

3. Warm up model
```
curl -s http://localhost:8000/warmup
```

4. Store a memory
```
curl -s -X POST http://localhost:8000/v1/remember \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"agent_id":"demo-agent","text":"The Eiffel Tower is in Paris.","metadata":{"source":"demo"}}'
```

5. Recall a memory
```
curl -s -X POST http://localhost:8000/v1/recall \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"agent_id":"demo-agent","query":"Where is the Eiffel Tower?","top_k":5,"recency_weight":0.15}'
```

6. Verify receipt (Hedera simulated by default)
```
curl -s "http://localhost:8000/v1/memories?agent_id=demo-agent&limit=5"
```

7. Optional: Stripe webhook test (signature check only)
```
curl -s -X POST http://localhost:8000/webhook/stripe -H "Stripe-Signature: t=1,v1=test" -d '{}'
```
