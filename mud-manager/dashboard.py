"""HTML dashboard and leaderboard API."""

import asyncio
from typing import Any

import asyncpg
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, JSONResponse

import observer

router = APIRouter()

_pool: asyncpg.Pool | None = None


def set_pool(pool: asyncpg.Pool) -> None:
    global _pool
    _pool = pool


# ---------------------------------------------------------------------------
# Leaderboard data
# ---------------------------------------------------------------------------

async def _leaderboard_data() -> list[dict]:
    async with _pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT
                a.id,
                a.character_name,
                a.character_class,
                a.status,
                a.tokens_used,
                a.death_count AS deaths,
                COUNT(li.id) AS total_cycles,
                AVG(EXTRACT(EPOCH FROM (li.responded_at - li.requested_at))) AS avg_latency,
                COUNT(CASE WHEN li.error IS NOT NULL AND li.error != '' THEN 1 END) AS error_count,
                CASE
                    WHEN SUM(COALESCE(li.cache_read_tokens,0) + COALESCE(li.input_tokens,0)) > 0
                    THEN SUM(COALESCE(li.cache_read_tokens,0))::float
                         / SUM(COALESCE(li.cache_read_tokens,0) + COALESCE(li.input_tokens,0))
                    ELSE 0
                END AS cache_hit_rate,
                AVG(li.output_tokens) AS avg_output_tokens,
                CASE
                    WHEN COUNT(li.id) > 0
                    THEN COUNT(CASE WHEN li.general_written IS NOT NULL AND li.general_written != '' THEN 1 END)::float
                         / COUNT(li.id)
                    ELSE 0
                END AS general_update_rate,
                (SELECT li2.actions
                 FROM llm_interactions li2
                 WHERE li2.agent_id = a.id
                 ORDER BY li2.requested_at DESC LIMIT 1) AS last_actions
            FROM agents a
            LEFT JOIN llm_interactions li ON li.agent_id = a.id
            WHERE a.status = 'active'
            GROUP BY a.id
            ORDER BY a.tokens_used DESC
        """)

    # Fetch live HP/XP/location from Observer for all active agents concurrently
    async def _live(name: str) -> tuple[int, int, str | None]:
        try:
            return await observer.stat(name)
        except Exception:
            return 0, 0, None

    live_results = await asyncio.gather(*[_live(r["character_name"]) for r in rows])

    results = []
    for row, (hp, xp, location) in zip(rows, live_results):
        last_action = ""
        if row["last_actions"]:
            import json
            try:
                actions = json.loads(row["last_actions"])
                last_action = actions[-1] if actions else ""
            except Exception:
                last_action = ""

        cycles = row["total_cycles"] or 0
        errors = row["error_count"] or 0
        tokens = row["tokens_used"] or 0

        results.append({
            "name": row["character_name"],
            "class": (row["character_class"] or "?").capitalize(),
            "status": row["status"],
            "hp": hp,
            "xp": xp,
            "location": location or "—",
            "tokens": tokens,
            "tokens_per_xp": round(tokens / xp, 1) if xp else "—",
            "deaths": int(row["deaths"] or 0),
            "cycles": cycles,
            "avg_latency": round(float(row["avg_latency"] or 0), 2),
            "error_count": errors,
            "error_rate": round(errors / cycles * 100, 1) if cycles else 0.0,
            "cache_hit_rate": round(float(row["cache_hit_rate"] or 0) * 100, 1),
            "avg_output_tokens": round(float(row["avg_output_tokens"] or 0)),
            "general_update_rate": round(float(row["general_update_rate"] or 0) * 100, 1),
            "last_action": last_action,
        })

    results.sort(key=lambda r: r["xp"], reverse=True)
    return results


@router.get("/api/leaderboard")
async def leaderboard() -> JSONResponse:
    data = await _leaderboard_data()
    return JSONResponse(data)


# ---------------------------------------------------------------------------
# HTML dashboard
# ---------------------------------------------------------------------------

_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>MudBrain Dashboard</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0d1117; color: #c9d1d9; font-family: monospace; font-size: 13px; padding: 16px; }
  h1 { color: #58a6ff; margin-bottom: 4px; font-size: 18px; }
  .updated { color: #8b949e; font-size: 11px; margin-bottom: 16px; }
  table { width: 100%; border-collapse: collapse; }
  th, td { padding: 6px 10px; text-align: right; white-space: nowrap; }
  td:first-child, th:first-child { text-align: left; }
  thead tr.group th { background: #161b22; color: #8b949e; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; border-bottom: 1px solid #21262d; padding-bottom: 2px; }
  thead tr.cols th { background: #161b22; color: #6e7681; font-size: 11px; border-bottom: 2px solid #30363d; }
  tbody tr { border-bottom: 1px solid #21262d; }
  tbody tr:hover { background: #161b22; }
  .name { color: #e6edf3; font-weight: bold; }
  .class { color: #8b949e; }
  .active { color: #3fb950; }
  .dead { color: #f85149; }
  .loc { color: #79c0ff; max-width: 140px; overflow: hidden; text-overflow: ellipsis; }
  .hi { color: #3fb950; }
  .mid { color: #e3b341; }
  .lo { color: #f85149; }
  .dim { color: #6e7681; }
  .action { color: #8b949e; max-width: 120px; overflow: hidden; text-overflow: ellipsis; }
  .sep { border-left: 1px solid #30363d; }
</style>
</head>
<body>
<h1>MudBrain</h1>
<div class="updated" id="ts">Loading...</div>
<table>
  <thead>
    <tr class="group">
      <th colspan="3"></th>
      <th colspan="3" class="sep">LIVE</th>
      <th colspan="2" class="sep">TOKENS</th>
      <th colspan="3" class="sep">HEALTH</th>
      <th colspan="4" class="sep">EFFICIENCY</th>
      <th class="sep"></th>
    </tr>
    <tr class="cols">
      <th>Name</th><th>Class</th><th>Status</th>
      <th class="sep">HP</th><th>XP</th><th>Location</th>
      <th class="sep">Used</th><th>/ XP</th>
      <th class="sep">Deaths</th><th>Cycles</th><th>Errors</th>
      <th class="sep">Latency</th><th>Cache%</th><th>Out tok</th><th>Gen%</th>
      <th class="sep">Last Action</th>
    </tr>
  </thead>
  <tbody id="body"></tbody>
  <tfoot id="foot"></tfoot>
</table>
<script>
function cls(v, lo, hi) {
  if (v >= hi) return 'hi';
  if (v >= lo) return 'mid';
  return 'lo';
}
function fmt(n) { return n?.toLocaleString() ?? '—'; }

async function refresh() {
  try {
    const rows = await fetch('/api/leaderboard').then(r => r.json());
    const tbody = document.getElementById('body');
    tbody.innerHTML = rows.map(r => `
      <tr>
        <td class="name">${r.name}</td>
        <td class="class">${r.class}</td>
        <td class="${r.status}">${r.status}</td>
        <td class="sep">${r.hp > 0 ? r.hp : '<span class="dim">—</span>'}</td>
        <td>${fmt(r.xp)}</td>
        <td class="loc">${r.location}</td>
        <td class="sep">${fmt(r.tokens)}</td>
        <td>${r.tokens_per_xp === '—' ? '<span class="dim">—</span>' : r.tokens_per_xp}</td>
        <td class="sep ${r.deaths > 0 ? 'lo' : ''}">${r.deaths}</td>
        <td>${fmt(r.cycles)}</td>
        <td class="${r.error_rate > 5 ? 'lo' : r.error_rate > 0 ? 'mid' : ''}">${r.error_count} <span class="dim">(${r.error_rate}%)</span></td>
        <td class="sep ${cls(r.avg_latency, 3, 10) === 'hi' ? 'lo' : ''}">${r.avg_latency}s</td>
        <td class="${cls(r.cache_hit_rate, 50, 75)}">${r.cache_hit_rate}%</td>
        <td>${r.avg_output_tokens}</td>
        <td>${r.general_update_rate}%</td>
        <td class="sep action">${r.last_action ? '"' + r.last_action + '"' : '<span class="dim">—</span>'}</td>
      </tr>`).join('');
    document.getElementById('ts').textContent = 'Updated ' + new Date().toLocaleTimeString();

    if (rows.length > 0) {
      const avg = k => rows.reduce((s, r) => s + (typeof r[k] === 'number' ? r[k] : 0), 0) / rows.length;
      const sum = k => rows.reduce((s, r) => s + (typeof r[k] === 'number' ? r[k] : 0), 0);
      document.getElementById('foot').innerHTML = `
        <tr style="border-top:2px solid #30363d; color:#8b949e;">
          <td><em>avg</em></td><td>—</td><td>—</td>
          <td class="sep">—</td>
          <td>${Math.round(avg('xp')).toLocaleString()}</td>
          <td>—</td>
          <td class="sep">${Math.round(sum('tokens')).toLocaleString()}</td>
          <td>—</td>
          <td class="sep">${avg('deaths').toFixed(1)}</td>
          <td>${Math.round(avg('cycles')).toLocaleString()}</td>
          <td>${avg('error_rate').toFixed(1)}%</td>
          <td class="sep">${avg('avg_latency').toFixed(2)}s</td>
          <td>${avg('cache_hit_rate').toFixed(1)}%</td>
          <td>${Math.round(avg('avg_output_tokens'))}</td>
          <td>${avg('general_update_rate').toFixed(1)}%</td>
          <td class="sep">—</td>
        </tr>`;
    }
  } catch(e) {
    document.getElementById('ts').textContent = 'Error: ' + e.message;
  }
}

refresh();
setInterval(refresh, 5000);
</script>
</body>
</html>"""


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    return HTMLResponse(_HTML)
