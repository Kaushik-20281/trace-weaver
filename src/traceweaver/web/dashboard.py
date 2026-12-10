from __future__ import annotations

DASHBOARD_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>TraceWeaver // Neuro-Symbolic Claim Audit</title>
  <style>
    body { background:#0d1117; color:#e6edf3; font-family:ui-monospace,Consolas,monospace; margin:0; padding:24px; }
    h1 { color:#00ff41; margin:0 0 6px; font-size:22px; }
    .sub { color:#8b949e; margin-bottom:20px; font-size:13px; }
    .grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
    .card { background:#161b22; border:1px solid #30363d; border-radius:8px; padding:16px; }
    button, select, input { background:#21262d; color:#e6edf3; border:1px solid #30363d; padding:8px 12px; border-radius:6px; font-family:inherit; }
    button.primary { background:#00ff41; color:#0d1117; font-weight:700; cursor:pointer; }
    .badge { padding:2px 8px; border-radius:4px; font-size:12px; font-weight:700; }
    .SUPPORTED { background:#0f291e; color:#00ff41; }
    .CONTRADICTED { background:#3d1418; color:#ff7b72; }
    .UNSUPPORTED { background:#342608; color:#d29922; }
    .claim-box { border-left:3px solid #30363d; padding:8px 12px; margin:10px 0; background:#0d1117; }
    svg { width:100%; height:220px; background:#0d1117; border-radius:6px; border:1px solid #30363d; }
  </style>
</head>
<body>
  <h1>>_ TraceWeaver v1.0</h1>
  <div class="sub">Neuro-Symbolic Claim Verification, Conformal Calibration & RBAC Audit FSM</div>
  <div class="card" style="margin-bottom:16px; display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
    <select id="scenario">
      <option value="clinical_trial">Phase-III Oncology Trial Audit</option>
      <option value="financial_audit">Q3 Fintech Liquidity Audit</option>
    </select>
    <button class="primary" onclick="runAudit()">Run Verification Pipeline</button>
    <input id="user" placeholder="username (lead-demo)" size="18" />
    <input id="pass" type="password" placeholder="password" size="16" />
    <button onclick="login()">Operator Sign-In</button>
    <span id="authStatus" style="color:#8b949e;font-size:12px;">Mode: Read-Only Viewer</span>
  </div>
  <div class="grid">
    <div class="card">
      <h3 style="margin-top:0;color:#00ff41;">Claim Audit & Counterfactual Diffs</h3>
      <div id="metrics" style="margin-bottom:10px;font-size:13px;"></div>
      <div id="actions" style="margin-bottom:10px;display:flex;gap:8px;"></div>
      <div id="claims"></div>
    </div>
    <div class="card">
      <h3 style="margin-top:0;color:#00ff41;">Bipartite Evidence Knowledge Graph</h3>
      <svg id="graph" viewBox="0 0 500 220"></svg>
      <h4 style="color:#00ff41;">Immutable Audit Trail</h4>
      <pre id="auditLog" style="font-size:11px;color:#8b949e;max-height:160px;overflow:auto;"></pre>
    </div>
  </div>
<script>
let token = "";
let currentReportId = "";
async function login() {
  const res = await fetch('/api/auth', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({username: document.getElementById('user').value, password: document.getElementById('pass').value})
  });
  const data = await res.json();
  if (res.ok) { token = data.token; document.getElementById('authStatus').textContent = 'Signed in: ' + data.role; }
  else { document.getElementById('authStatus').textContent = 'Auth failed'; }
}
async function transition(target) {
  await fetch('/api/transition', {
    method:'POST',
    headers:{'Content-Type':'application/json', 'Authorization':'Bearer ' + token},
    body: JSON.stringify({report_id: currentReportId, state: target})
  });
  loadLog();
}
async function loadLog() {
  const res = await fetch('/api/audit-log');
  document.getElementById('auditLog').textContent = JSON.stringify(await res.json(), null, 2);
}
async function runAudit() {
  const sc = document.getElementById('scenario').value;
  const res = await fetch('/api/analyze?scenario=' + encodeURIComponent(sc));
  const data = await res.json();
  currentReportId = data.report_id;
  document.getElementById('metrics').textContent =
    `Report: ${data.report_id} | State: ${data.state} | Trust: ${data.trust_score}% | Latency: ${data.latency_ms} ms`;
  const act = document.getElementById('actions');
  act.innerHTML = '';
  ['UNDER_REVIEW','APPROVED','REJECTED'].forEach(st => {
    const b = document.createElement('button');
    b.textContent = 'Set ' + st;
    b.onclick = () => transition(st);
    act.appendChild(b);
  });
  const box = document.getElementById('claims');
  box.innerHTML = '';
  data.results.forEach(r => {
    const div = document.createElement('div');
    div.className = 'claim-box';
    const badge = document.createElement('span');
    badge.className = 'badge ' + r.verdict;
    badge.textContent = `${r.verdict} (95% CI: ${r.conformal_lower}–${r.conformal_upper} | PR: ${r.pagerank_authority})`;
    const p = document.createElement('p');
    p.textContent = `${r.claim.claim_id}: ${r.claim.text}`;
    const rem = document.createElement('div');
    rem.style.color = '#8b949e'; rem.style.fontSize = '12px';
    rem.textContent = r.remediation;
    div.append(badge, p, rem);
    box.appendChild(div);
  });
  renderGraph(data);
  loadLog();
}
function renderGraph(data) {
  const svg = document.getElementById('graph');
  svg.innerHTML = '';
  const pos = {};
  data.graph_nodes.forEach((n, i) => {
    const isClaim = n.kind === 'claim';
    const x = isClaim ? 360 : 120;
    const y = 45 + (i % 4) * 48;
    pos[n.id] = {x, y};
  });
  data.graph_edges.forEach(e => {
    if (!pos[e.source] || !pos[e.target]) return;
    const line = document.createElementNS('http://www.w3.org/2000/svg','line');
    line.setAttribute('x1', pos[e.source].x); line.setAttribute('y1', pos[e.source].y);
    line.setAttribute('x2', pos[e.target].x); line.setAttribute('y2', pos[e.target].y);
    line.setAttribute('stroke', '#00ff41'); line.setAttribute('stroke-width', '1.5');
    svg.appendChild(line);
  });
  data.graph_nodes.forEach(n => {
    const {x, y} = pos[n.id];
    const c = document.createElementNS('http://www.w3.org/2000/svg','circle');
    c.setAttribute('cx', x); c.setAttribute('cy', y); c.setAttribute('r', '14');
    c.setAttribute('fill', n.kind === 'claim' ? '#1f6feb' : '#00ff41');
    const t = document.createElementNS('http://www.w3.org/2000/svg','text');
    t.setAttribute('x', x + 20); t.setAttribute('y', y + 4);
    t.setAttribute('fill', '#e6edf3'); t.setAttribute('font-size', '11');
    t.textContent = n.id;
    svg.append(c, t);
  });
}
runAudit();
</script>
</body>
</html>
"""