# Python SDK

Example:

```python
from edge_memory_sdk import EdgeMemory
sdk = EdgeMemory(api_key="<API_KEY>", base_url="http://localhost:8000")
print(sdk.remember("demo-agent", "Paris is in France", {"source":"sdk"}))
print(sdk.recall("demo-agent", "Where is Paris?", top_k=3))
print(sdk.list_memories("demo-agent", limit=5))
```
