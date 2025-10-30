from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    # Minimal in-app dashboard to visualize memories and Hedera verification
    html = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <title>EdgeMemory — Proof Dashboard</title>
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; }
    .row { border: 1px solid #e5e7eb; padding: 12px; border-radius: 8px; margin-bottom: 10px; }
    .badge { padding: 2px 8px; border-radius: 999px; font-size: 12px; }
    .ok { background: #dcfce7; color: #166534; }
    .pending { background: #fee2e2; color: #991b1b; }
    input, button { padding: 8px; margin-right: 6px; }
    code { background: #f3f4f6; padding: 2px 4px; border-radius: 4px; }
  </style>
</head>
<body>
  <h1>EdgeMemory — Verifiable AI Memory</h1>
  <p>Enter your API key and agent_id to view memories and verify Hedera proofs.</p>
  <div>
    <input id="apiKey" type="password" placeholder="API Key" size="50" />
    <input id="agentId" type="text" placeholder="Agent ID" value="demo-agent" />
    <button onclick="loadMemories()">Load</button>
  </div>
  <div id="list" style="margin-top: 16px;"></div>

<script>
async function loadMemories() {
  const k = document.getElementById('apiKey').value.trim();
  const a = document.getElementById('agentId').value.trim();
  const list = document.getElementById('list');
  list.innerHTML = 'Loading...';
  const headers = { 'x-api-key': k };
  const res = await fetch(`/v1/memories?agent_id=${encodeURIComponent(a)}&limit=20`, { headers });
  if (!res.ok) { list.textContent = 'Failed to load memories'; return; }
  const data = await res.json();
  const items = data.memories || [];
  let html = '';
  for (const m of items) {
    const vr = await fetch(`/v1/verify/${m.memory_id}`, { headers });
    let v = { verified: false };
    try { v = await vr.json(); } catch {}
    const cls = v.verified ? 'ok' : 'pending';
    const tag = v.verified ? 'Verified on Hedera' : 'Not verified';
    const link = v.mirror_link ? `<a href="${v.mirror_link}" target="_blank">mirror</a>` : '';
    html += `<div class=\"row\">`+
      `<div><strong>ID</strong>: <code>${m.memory_id}</code></div>`+
      `<div><strong>Created</strong>: ${m.created_at}</div>`+
      `<div><strong>Proof</strong>: <span class=\"badge ${cls}\">${tag}</span> ${link}</div>`+
      `</div>`;
  }
  list.innerHTML = html || 'No memories yet.';
}
</script>
</body>
</html>
    """
    return HTMLResponse(html)
