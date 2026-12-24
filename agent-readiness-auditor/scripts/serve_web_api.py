#!/usr/bin/env python3
"""
Zero-Dependency Standalone Web Service, REST API & Remote Streamable HTTP MCP Server
powered by the exact same `engine/` as the Claude Code / Antigravity skill!

Endpoints exposed automatically on `python serve_web_api.py --port 8787`:
  - GET  /                              -> Interactive Web Scanner UI (Peec 0-5 Ladder + 4 Sub-Scores + 1-Click Fix Prompt)
  - POST /api/v1/scan                   -> JSON API (`{"url": "https://example.com", "mode": "fast"}`)
  - GET  /checklist.md?domain=<domain>  -> Dynamic Markdown checklist & coding-agent fix brief
  - POST /mcp                           -> Streamable HTTP MCP Server (exposes `scan_site` tool to Claude / Cursor / Antigravity!)
  - GET  /.well-known/mcp/server-card.json -> Self-describing MCP Server Card (practices what it preaches!)
  - GET  /llms.txt                      -> Machine-readable service documentation
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import urllib.parse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_readiness_report import build_markdown_reports  # noqa: E402
from engine.http_probe import SSRFBlockedError  # noqa: E402
from engine.runner import run_agent_readiness_scan  # noqa: E402

WEB_UI_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Is My Site Agent-Ready? — AI Agent Readiness Scanner</title>
<style>
  :root { --bg: #f7f8fa; --card: #ffffff; --ink: #111827; --muted: #4b5563; --line: #e5e7eb; --acc: #0b5c47; --fail: #dc2626; --warn: #d97706; --ok: #059669; }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.5; }
  main { max-width: 1040px; margin: 0 auto; padding: 40px 20px 80px; }
  h1 { font-size: 2rem; margin: 0 0 8px; letter-spacing: -0.02em; }
  .sub { color: var(--muted); margin: 0 0 24px; }
  form.scan-bar { display: flex; gap: 10px; flex-wrap: wrap; background: var(--card); padding: 14px; border: 1px solid var(--line); border-radius: 12px; }
  input[type="url"], input[type="text"] { flex: 1 1 320px; font-size: 16px; padding: 11px 14px; border: 1px solid var(--line); border-radius: 8px; }
  select, button { font-size: 15px; padding: 11px 16px; border-radius: 8px; border: 1px solid var(--line); background: var(--card); cursor: pointer; min-height: 44px; }
  button.primary { background: var(--acc); color: #fff; border-color: var(--acc); font-weight: 600; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin: 22px 0; }
  .stat { background: var(--card); border: 1px solid var(--line); border-radius: 10px; padding: 14px 16px; }
  .stat .lbl { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .stat .val { font-size: 1.65rem; font-weight: 700; font-variant-numeric: tabular-nums; margin-top: 4px; }
  .panel { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 18px; margin-top: 16px; }
  pre { background: #111827; color: #f9fafb; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 13px; white-space: pre-wrap; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
  .b-PASS, .b-EXP_PASS { color: var(--ok); font-weight: 700; }
  .b-WARN, .b-EXP_WARN { color: var(--warn); font-weight: 700; }
  .b-FAIL, .b-BLOCKED, .b-EXP_FAIL { color: var(--fail); font-weight: 700; }
</style>
</head>
<body>
<main>
  <h1>Is My Site Agent-Ready?</h1>
  <p class="sub">5-Level Maturity Ladder + Token Cost + Browser Accessibility Tree + AEO Citability + Safety Gate. Also available via <code>POST /api/v1/scan</code> and MCP <code>/mcp</code>.</p>
  <form class="scan-bar" id="scanForm" toolname="scan_website_agent_readiness" tooldescription="Audit a public URL for AI crawler, RAG, and browser-agent readiness">
    <label for="urlInput" style="position:absolute;left:-9999px">Website URL</label>
    <input id="urlInput" name="url" type="text" placeholder="https://example.com" required>
    <label for="modeSelect" style="position:absolute;left:-9999px">Scan Mode</label>
    <select id="modeSelect" name="mode">
      <option value="fast">Fast Scan (~40s)</option>
      <option value="full">Full Deep Scan (~2m)</option>
    </select>
    <button type="submit" class="primary" id="runBtn">Run Audit</button>
  </form>
  <div id="statusMsg" aria-live="polite" style="margin-top:14px;color:var(--muted)"></div>
  <div id="results" hidden></div>
</main>
<script>
document.getElementById('scanForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const url = document.getElementById('urlInput').value.trim();
  const mode = document.getElementById('modeSelect').value;
  const btn = document.getElementById('runBtn');
  const msg = document.getElementById('statusMsg');
  const out = document.getElementById('results');
  btn.disabled = true;
  out.hidden = true;
  msg.textContent = 'Probing robots.txt, 58 AI bots, protocols, tokens, binary C2PA media provenance, safety, and Chrome A11y tree...';
  try {
    const r = await fetch('/api/v1/scan', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ url, mode }) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || d.error || 'Scan failed');
    msg.textContent = `Completed in ${(d.duration_ms/1000).toFixed(1)}s — ${d.target.domain} (${d.target.detected_cms}, ${d.target.site_type})`;
    const sc = d.scores;
    const rows = d.checks.map(c => `<tr><td><code>${c.id}</code></td><td><code>${c.priority}${c.is_gate?' G':''}</code></td><td class="b-${c.status}">${c.status}</td><td><strong>${c.title}</strong><br><span style="color:#4b5563">${c.evidence}</span></td></tr>`).join('');
    out.innerHTML = `
      <div class="grid">
        <div class="stat"><div class="lbl">Maturity Level</div><div class="val" style="font-size:1.25rem">${d.peec_maturity.label}</div></div>
        <div class="stat"><div class="lbl">Overall Score</div><div class="val">${sc.overall}/100</div></div>
        <div class="stat"><div class="lbl">Access & Discovery</div><div class="val">${sc.access_and_discovery}/100</div></div>
        <div class="stat"><div class="lbl">Readability & Tokens</div><div class="val">${sc.readability_and_tokens}/100</div></div>
        <div class="stat"><div class="lbl">Actionability & A11y</div><div class="val">${sc.actionability_and_a11y ?? 'N/A'}</div></div>
        <div class="stat"><div class="lbl">Citability & AEO</div><div class="val">${sc.citability_and_aeo}/100</div></div>
      </div>
      <div class="panel">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
          <strong>Fix Prompt for Claude Code / Antigravity / Cursor</strong>
          <button type="button" id="copyBtn">Copy Fix Prompt</button>
        </div>
        <pre id="fixPromptBox"></pre>
      </div>
      <div class="panel">
        <strong>All Checks (${d.checks.length})</strong>
        <table><thead><tr><th>ID</th><th>Prio</th><th>Status</th><th>Check & Evidence</th></tr></thead><tbody>${rows}</tbody></table>
      </div>`;
    document.getElementById('fixPromptBox').textContent = d.coding_agent_fix_prompt;
    document.getElementById('copyBtn').onclick = () => {
      navigator.clipboard.writeText(d.coding_agent_fix_prompt);
      document.getElementById('copyBtn').textContent = 'Copied!';
    };
    out.hidden = false;
  } catch (err) {
    msg.textContent = 'Error: ' + err.message;
  } finally {
    btn.disabled = false;
  }
});
</script>
</body>
</html>
"""


class AgentReadinessHTTPHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, obj: dict, content_type: str = "application/json; charset=utf-8") -> None:
        raw = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Vary", "Accept")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_text(self, status: int, txt: str, content_type: str) -> None:
        raw = txt.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Vary", "Accept")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            if "text/markdown" in self.headers.get("Accept", ""):
                self._send_text(200, "# Agent Readiness Scanner Service\n\n- `POST /api/v1/scan` with `{\"url\": \"https://example.com\"}`\n- `GET /checklist.md?domain=example.com`\n- `POST /mcp` (Streamable HTTP MCP)\n", "text/markdown; charset=utf-8")
                return
            self._send_text(200, WEB_UI_HTML, "text/html; charset=utf-8")
            return

        if parsed.path == "/llms.txt":
            llms = (
                "# Agent Readiness Auditor Service\n\n"
                "> Stateless AI agent readiness, token-cost, accessibility-tree, AEO citability, and safety scanner.\n\n"
                "## Endpoints\n"
                "- [Scan API](/api/v1/scan): POST `{\"url\": \"https://example.com\", \"mode\": \"fast\"}` -> full v3.2 (102-check deterministic) JSON report\n"
                "- [Dynamic Fix Checklist](/checklist.md): GET `/checklist.md?domain=example.com` -> Markdown report\n"
                "- [MCP Server Card](/.well-known/mcp/server-card.json): Streamable HTTP MCP at `/mcp`\n"
            )
            self._send_text(200, llms, "text/plain; charset=utf-8")
            return

        if parsed.path in ("/.well-known/mcp/server-card.json", "/.well-known/mcp.json"):
            card = {
                "$schema": "https://static.modelcontextprotocol.io/schemas/mcp-server-card/v1.json",
                "version": "1.0",
                "protocolVersion": "2025-06-18",
                "serverInfo": {"name": "agent-readiness-auditor", "title": "AI Agent Readiness Auditor (102 Deterministic URL Checks)", "version": "3.2.0"},
                "description": "Audit any public website for AI crawler reachability, token efficiency, browser-agent A11y tree, AEO citability, and prompt-injection safety.",
                "transport": {"type": "streamable-http", "endpoint": "/mcp"},
                "authentication": {"required": False},
                "tools": [{
                    "name": "scan_site",
                    "title": "Scan Website Agent Readiness",
                    "description": "Run a stateless Agent Readiness audit on a public URL and return Peec 0-5 level, 0-100 scores, and prioritized fixes.",
                    "annotations": {"readOnlyHint": True, "destructiveHint": False},
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "url": {"type": "string", "description": "Public https:// URL or domain"},
                            "mode": {"type": "string", "enum": ["fast", "full"], "default": "fast"},
                        },
                        "required": ["url"],
                    },
                }],
            }
            self._send_json(200, card)
            return

        if parsed.path == "/checklist.md":
            qs = urllib.parse.parse_qs(parsed.query)
            dom = (qs.get("domain") or qs.get("url") or [""])[0].strip()
            if not dom:
                self._send_json(400, {"type": "about:blank", "title": "Missing domain query parameter", "status": 400}, "application/problem+json")
                return
            try:
                rep = run_agent_readiness_scan(dom, mode="fast", headless=True, allow_private=False)
                audit_md, fix_md = build_markdown_reports(rep)
                self._send_text(200, fix_md + "\n\n---\n\n" + audit_md, "text/markdown; charset=utf-8")
            except SSRFBlockedError as exc:
                self._send_json(400, {"type": "about:blank", "title": "Invalid URL", "status": 400, "detail": str(exc)}, "application/problem+json")
            except Exception as exc:
                self._send_json(500, {"type": "about:blank", "title": "Scan failed", "status": 500, "detail": str(exc)}, "application/problem+json")
            return

        self._send_json(404, {"type": "about:blank", "title": "Not Found", "status": 404}, "application/problem+json")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if length > 65536:
            self._send_json(413, {"error": "payload_too_large", "detail": "Request body exceeds 64 KB"}, "application/problem+json")
            return
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else "{}"
        try:
            body = json.loads(raw_body)
        except Exception:
            self._send_json(400, {"type": "about:blank", "title": "Invalid JSON", "status": 400}, "application/problem+json")
            return

        if parsed.path == "/api/v1/scan":
            target_url = str(body.get("url") or "").strip()
            mode = "full" if body.get("mode") == "full" else "fast"
            if not target_url:
                self._send_json(400, {"type": "about:blank", "title": "Missing 'url' field", "status": 400}, "application/problem+json")
                return
            try:
                rep = run_agent_readiness_scan(target_url, mode=mode, headless=True, allow_private=False)
                self._send_json(200, rep)
            except SSRFBlockedError as exc:
                self._send_json(400, {"type": "about:blank", "title": "Blocked URL", "status": 400, "detail": str(exc)}, "application/problem+json")
            except Exception as exc:
                self._send_json(500, {"type": "about:blank", "title": "Scan Error", "status": 500, "detail": str(exc)}, "application/problem+json")
            return

        if parsed.path == "/mcp":
            rpc_id = body.get("id")
            method = body.get("method", "")
            if method == "initialize":
                self._send_json(200, {
                    "jsonrpc": "2.0",
                    "id": rpc_id,
                    "result": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "agent-readiness-auditor", "version": "3.2.0"},
                    },
                })
                return
            if method == "tools/list":
                self._send_json(200, {
                    "jsonrpc": "2.0",
                    "id": rpc_id,
                    "result": {
                        "tools": [{
                            "name": "scan_site",
                            "description": "Audit a public URL for AI crawler reachability, token efficiency, browser-agent A11y tree, AEO citability, and prompt-injection safety.",
                            "annotations": {"readOnlyHint": True, "destructiveHint": False},
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "url": {"type": "string"},
                                    "mode": {"type": "string", "enum": ["fast", "full"], "default": "fast"},
                                },
                                "required": ["url"],
                            },
                        }],
                    },
                })
                return
            if method == "tools/call":
                params = body.get("params") or {}
                args = params.get("arguments") or {}
                if params.get("name") != "scan_site" or not args.get("url"):
                    self._send_json(200, {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32602, "message": "Invalid tool or missing 'url'"}})
                    return
                try:
                    rep = run_agent_readiness_scan(str(args["url"]), mode=("full" if args.get("mode") == "full" else "fast"), headless=True, allow_private=False)
                    self._send_json(200, {
                        "jsonrpc": "2.0",
                        "id": rpc_id,
                        "result": {
                            "content": [{"type": "text", "text": rep["coding_agent_fix_prompt"]}],
                            "structuredContent": rep,
                        },
                    })
                except Exception as exc:
                    self._send_json(200, {"jsonrpc": "2.0", "id": rpc_id, "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]}})
                return

            self._send_json(200, {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Method '{method}' not found"}})
            return

        self._send_json(404, {"type": "about:blank", "title": "Not Found", "status": 404}, "application/problem+json")


def main() -> int:
    ap = argparse.ArgumentParser(description="Start the Agent Readiness Web UI, REST API & Remote MCP Server.")
    ap.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1; use 0.0.0.0 behind Nginx/Cloudflare)")
    ap.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787)")
    args = ap.parse_args()

    srv = ThreadingHTTPServer((args.host, args.port), AgentReadinessHTTPHandler)
    print(f"[agent-readiness-service] Listening on http://{args.host}:{args.port}/")
    print(f"  - Web UI:      http://{args.host}:{args.port}/")
    print(f"  - JSON API:    POST http://{args.host}:{args.port}/api/v1/scan")
    print(f"  - Checklist:   GET  http://{args.host}:{args.port}/checklist.md?domain=example.com")
    print(f"  - MCP Server:  POST http://{args.host}:{args.port}/mcp")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
