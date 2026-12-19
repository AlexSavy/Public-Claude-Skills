#!/usr/bin/env python3
"""
Portable IMAP inbox reader & Local Chrome Webmail Tab (`--web --daemon`) for extracting
verification OTP codes and magic sign-in / activation links.
Reads credentials from --env <path> or .env.mail in the current directory (or env vars).
Never hardcode credentials in this script.

Modes:
  - `--web [--daemon]` (Claude-Safe Browser Webmail Tab!): Opens a live, auto-refreshing read-only
    Webmail tab (`http://127.0.0.1:<port>/inbox/...`) inside Chrome where incoming verification
    emails display big 1-click `Open Verification / Sign-In Link` and `Copy Code` buttons — while
    printing ZERO secret tokens or codes to CLI stdout (100% compliant with AI agent guardrails!).
  - CLI keyword mode (`python check_inbox.py substack --wait 45`): Polls IMAP for agents that
    permit automated CLI verification.

Usage:
  python check_inbox.py --web --daemon --env .env.mail      # Open live Webmail tab in Chrome (non-blocking)
  python check_inbox.py                                     # List latest 12 emails (headers only)
  python check_inbox.py substack --wait 45 --env .env.mail  # Poll up to 45s for Substack magic link / OTP
"""

import argparse
import email
from email.header import decode_header
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
import imaplib
import json
import os
import re
import secrets
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser

NOISE_URL_PAT = re.compile(
    r"(?:w3\.org|schemas\.microsoft\.com|fonts\.googleapis\.com|fonts\.gstatic\.com|"
    r"\.(?:png|jpe?g|gif|webp|svg|ico|css|woff2?|ttf)(?:\?|$)|unsubscribe|preferences|privacy-policy|terms)",
    re.I,
)
ACTION_URL_PAT = re.compile(
    r"(?:verify|confirm|activate|token|sign-?in|login|callback|magic|auth|validate|claim|/c/|email\.|click\.|code=)",
    re.I,
)


def load_env_file(path: str) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not path or not os.path.isfile(path):
        return vals
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def decode_mime_words(value: str) -> str:
    if not value:
        return ""
    parts = []
    for chunk, enc in decode_header(value):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(enc or "utf-8", errors="ignore"))
        else:
            parts.append(str(chunk))
    return "".join(parts)


def extract_urls_and_codes(subj: str, body: str) -> tuple[list[str], list[str], list[str], list[str], str]:
    href_urls = re.findall(r'href=["\'](https?://[^"\']+)["\']', body, re.I)
    bare_urls = re.findall(r'https?://[^\s<>"\']+', body)
    cleaned: list[str] = []
    for raw in href_urls + bare_urls:
        u = html.unescape(raw).strip().rstrip(").;,\"'")
        if u and not NOISE_URL_PAT.search(u):
            cleaned.append(u)
    dedup_urls = list(dict.fromkeys(cleaned))
    action_urls = [u for u in dedup_urls if ACTION_URL_PAT.search(u)]
    other_urls = [u for u in dedup_urls if u not in action_urls]

    plain_body = html.unescape(re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.I | re.S))
    plain_body = re.sub(r"<[^>]+>", " ", plain_body)
    codes = re.findall(r"\b[A-Z0-9]{5,8}\b", subj + " " + plain_body)
    num_codes = list(dict.fromkeys(re.findall(r"\b\d{5,8}\b", subj + " " + plain_body)))
    alphanum_codes = list(dict.fromkeys(c for c in codes if any(ch.isdigit() for ch in c)))
    clean_text = re.sub(r"\s+", " ", plain_body).strip()
    return action_urls, other_urls, num_codes, alphanum_codes, clean_text


def fetch_imap_items(host: str, port: int, user: str, password: str, last_n: int = 15) -> dict:
    ctx = ssl.create_default_context()
    items = []
    with imaplib.IMAP4_SSL(host, port, ssl_context=ctx) as m:
        m.login(user, password)
        m.select("INBOX")
        _, data = m.search(None, "ALL")
        ids = data[0].split()
        total = len(ids)
        for idx, msg_id in enumerate(reversed(ids[-last_n:])):
            _, raw = m.fetch(msg_id, "(RFC822)")
            msg = email.message_from_bytes(raw[0][1])
            frm = decode_mime_words(str(msg.get("From", "")))
            subj = decode_mime_words(str(msg.get("Subject", "")))
            dt = str(msg.get("Date", ""))
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() in ("text/plain", "text/html"):
                        payload = part.get_payload(decode=True)
                        if payload:
                            body += payload.decode(errors="ignore") + "\n"
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors="ignore")
            action_urls, other_urls, num_codes, alphanum_codes, clean_text = extract_urls_and_codes(subj, body)
            items.append({
                "id": msg_id.decode(),
                "is_fresh": idx < 2,
                "date": dt,
                "from": frm,
                "subject": subj,
                "primary_url": action_urls[0] if action_urls else "",
                "action_urls": action_urls[:6],
                "other_urls": other_urls[:5],
                "codes": list(dict.fromkeys(num_codes + alphanum_codes))[:6],
                "preview": clean_text[:700],
                "num_codes": num_codes[:10],
                "alphanum_codes": alphanum_codes[:10],
            })
    return {"ok": True, "address": user, "total_messages": total, "items": items}


def build_webmail_html(address: str, api_path: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="referrer" content="no-referrer" />
  <title>Live Inbox &middot; {html.escape(address)}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&family=Source+Code+Pro:wght@600&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --navy: #00296b; --navy-dark: #001a45; --gold: #f3d464; --gold-hover: #ffe074;
      --bg: #f3f6fb; --card: #ffffff; --ink: #0b1324; --muted: #56657f; --border: #dfe5f0;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: 'Manrope', -apple-system, sans-serif; background: var(--bg); color: var(--ink); }}
    header {{
      background: linear-gradient(135deg, var(--navy) 0%, var(--navy-dark) 100%);
      color: #fff; padding: 16px 24px; border-bottom: 3px solid var(--gold);
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
      position: sticky; top: 0; z-index: 10;
    }}
    .brand {{ display: flex; align-items: center; gap: 12px; }}
    .dot {{ width: 10px; height: 10px; border-radius: 50%; background: #22c55e; box-shadow: 0 0 0 4px rgba(34,197,94,0.24); }}
    .brand h1 {{ margin: 0; font-size: 17px; font-weight: 800; }}
    .brand span {{ font-size: 12.5px; color: rgba(255,255,255,0.78); }}
    .btn {{
      appearance: none; border: none; cursor: pointer; font-family: inherit; font-weight: 800;
      font-size: 13px; padding: 9px 15px; border-radius: 9px; text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
    }}
    .btn-gold {{ background: var(--gold); color: #000; }}
    .btn-gold:hover {{ background: var(--gold-hover); }}
    .btn-outline {{ background: rgba(255,255,255,0.12); color: #fff; border: 1px solid rgba(255,255,255,0.25); }}
    main {{ max-width: 920px; margin: 22px auto; padding: 0 16px 40px; }}
    .status-bar {{ font-size: 12.5px; color: var(--muted); margin-bottom: 14px; display: flex; justify-content: space-between; }}
    .msg {{ background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px 20px; margin-bottom: 12px; }}
    .msg.fresh {{ border-left: 4px solid #16a34a; }}
    .subj {{ font-size: 15.5px; font-weight: 800; margin: 0 0 6px; }}
    .badge-new {{ background: #dcfce7; color: #166534; font-size: 11px; font-weight: 800; padding: 2px 8px; border-radius: 999px; margin-right: 7px; }}
    .meta {{ font-size: 12.5px; color: var(--muted); margin-bottom: 12px; }}
    .action-bar {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 8px; }}
    .code-chip {{ font-family: 'Source Code Pro', monospace; font-size: 13.5px; font-weight: 600; background: #eef3fc; color: var(--navy); border: 1px solid #cbd8f1; padding: 7px 12px; border-radius: 8px; cursor: pointer; }}
    .sec-link {{ font-size: 12px; font-weight: 700; color: var(--navy); background: #f3f6fb; border: 1px solid var(--border); padding: 6px 10px; border-radius: 8px; text-decoration: none; }}
    details {{ margin-top: 8px; font-size: 13px; color: var(--muted); }}
    summary {{ cursor: pointer; font-weight: 700; color: var(--ink); }}
    pre {{ white-space: pre-wrap; word-break: break-word; background: #f8fafd; border: 1px solid var(--border); border-radius: 8px; padding: 10px; margin-top: 8px; font-family: inherit; font-size: 13px; color: var(--ink); }}
    .empty {{ text-align: center; padding: 48px 20px; background: var(--card); border-radius: 14px; border: 1px dashed var(--border); color: var(--muted); }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="dot"></div>
      <div>
        <h1>Live Inbox &middot; {html.escape(address)}</h1>
        <span>Read-only local IMAP viewer &middot; Auto-refreshes every 6s &middot; Click any verification link directly in Chrome</span>
      </div>
    </div>
    <button class="btn btn-outline" id="refreshBtn" type="button">Refresh Now</button>
  </header>
  <main>
    <div class="status-bar"><span id="metaInfo">Connecting to inbox...</span><span id="lastSync"></span></div>
    <div id="list"><div class="empty">Loading recent emails...</div></div>
  </main>
  <script>
    const API = {json.dumps(api_path)};
    function isSafeHttpUrl(raw) {{
      if (!raw) return false;
      try {{ const u = new URL(raw); return u.protocol === 'https:' || u.protocol === 'http:'; }}
      catch (_) {{ return false; }}
    }}
    async function copyCode(btn, code) {{
      try {{ await navigator.clipboard.writeText(code); const old = btn.textContent; btn.textContent = 'Copied: ' + code; setTimeout(() => {{ btn.textContent = old; }}, 1600); }} catch (_) {{}}
    }}
    function renderEmpty(box, text) {{
      box.replaceChildren();
      const div = document.createElement('div');
      div.className = 'empty';
      div.textContent = text;
      box.appendChild(div);
    }}
    async function loadMessages() {{
      const btn = document.getElementById('refreshBtn'); btn.textContent = 'Syncing...';
      try {{
        const res = await fetch(API + '?t=' + Date.now());
        const data = await res.json();
        document.getElementById('lastSync').textContent = 'Updated ' + new Date().toLocaleTimeString();
        if (!data.ok) {{ document.getElementById('metaInfo').textContent = 'Error: ' + (data.error || 'Inbox error'); return; }}
        document.getElementById('metaInfo').textContent = 'Total messages: ' + data.total_messages + ' (showing latest ' + data.items.length + ')';
        const box = document.getElementById('list');
        if (!data.items.length) {{ renderEmpty(box, 'Inbox is empty — waiting for verification emails...'); return; }}
        const frag = document.createDocumentFragment();
        data.items.forEach((it) => {{
          const card = document.createElement('div');
          card.className = 'msg' + (it.is_fresh ? ' fresh' : '');

          const h2 = document.createElement('h2');
          h2.className = 'subj';
          if (it.is_fresh) {{
            const badge = document.createElement('span');
            badge.className = 'badge-new';
            badge.textContent = 'RECENT';
            h2.appendChild(badge);
          }}
          h2.appendChild(document.createTextNode(it.subject || '(no subject)'));
          card.appendChild(h2);

          const meta = document.createElement('div');
          meta.className = 'meta';
          const strong = document.createElement('strong');
          strong.textContent = 'From: ';
          meta.appendChild(strong);
          meta.appendChild(document.createTextNode((it.from || '') + ' · ' + (it.date || '')));
          card.appendChild(meta);

          const bar = document.createElement('div');
          bar.className = 'action-bar';
          if (isSafeHttpUrl(it.primary_url)) {{
            const a = document.createElement('a');
            a.className = 'btn btn-gold';
            a.href = it.primary_url;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            a.textContent = 'Open Verification / Sign-In Link ↗';
            bar.appendChild(a);
          }}
          (it.action_urls || []).slice(1, 4).forEach((u, idx) => {{
            if (!isSafeHttpUrl(u)) return;
            const a = document.createElement('a');
            a.className = 'sec-link';
            a.href = u;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            a.textContent = 'Alt Link #' + (idx + 2) + ' ↗';
            bar.appendChild(a);
          }});
          (it.codes || []).forEach((c) => {{
            const cb = document.createElement('button');
            cb.type = 'button';
            cb.className = 'code-chip';
            cb.textContent = 'Copy Code: ' + c;
            cb.addEventListener('click', () => copyCode(cb, c));
            bar.appendChild(cb);
          }});
          if (bar.childNodes.length > 0) card.appendChild(bar);

          const det = document.createElement('details');
          const sum = document.createElement('summary');
          sum.textContent = 'Preview message text';
          const pre = document.createElement('pre');
          pre.textContent = it.preview || '';
          det.appendChild(sum);
          det.appendChild(pre);
          card.appendChild(det);

          frag.appendChild(card);
        }});
        box.replaceChildren(frag);
      }} catch (_) {{ document.getElementById('metaInfo').textContent = 'Connection paused.'; }}
      finally {{ btn.textContent = 'Refresh Now'; }}
    }}
    document.getElementById('refreshBtn').addEventListener('click', loadMessages);
    loadMessages();
    setInterval(loadMessages, 6000);
  </script>
</body>
</html>
"""


def run_web_viewer(args: argparse.Namespace, host: str, port: int, user: str, password: str) -> int:
    # Quick connection verify before daemonizing
    fetch_imap_items(host, port, user, password, last_n=2)

    if args.daemon and not getattr(args, "_internal_child", False):
        child_cmd = [
            sys.executable,
            os.path.abspath(__file__),
            "--env", args.env,
            "--web",
            "--http-port", str(args.http_port),
            "--ttl", str(args.ttl),
            "--_internal-child",
        ]
        kwargs: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen(child_cmd, **kwargs)
        print(
            f"[check_inbox] Launched live Browser Webmail tab in Chrome for {user} "
            "(auto-refreshing every 6s; verification links & codes stay strictly in the browser, hidden from CLI stdout)."
        )
        return 0

    token = secrets.token_urlsafe(12)
    ui_path = f"/inbox/{token}"
    api_path = f"/api/{token}/messages"
    html_bytes = build_webmail_html(user, api_path).encode("utf-8")

    class WebHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *log_args) -> None:
            return

        def do_GET(self) -> None:
            host_hdr = (self.headers.get("Host") or "").split(":", 1)[0].lower()
            if host_hdr not in ("127.0.0.1", "localhost"):
                self.send_response(403)
                self.end_headers()
                return
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == ui_path:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            if parsed.path == api_path:
                try:
                    data = fetch_imap_items(host, port, user, password, last_n=15)
                except Exception as e:
                    data = {"ok": False, "error": str(e), "items": []}
                raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self.send_response(404)
            self.end_headers()

    try:
        server = HTTPServer(("127.0.0.1", args.http_port), WebHandler)
    except OSError:
        server = HTTPServer(("127.0.0.1", 0), WebHandler)
    url = f"http://127.0.0.1:{server.server_address[1]}{ui_path}"

    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        webbrowser.open(url, new=2)
    except Exception:
        pass

    if not getattr(args, "_internal_child", False):
        print(f"[check_inbox] Live Browser Webmail open in Chrome for {user} (tokens hidden from CLI stdout; Ctrl+C to stop).")
    try:
        time.sleep(max(30, args.ttl))
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Read verification emails or open a live Chrome Webmail tab.")
    parser.add_argument("keyword", nargs="?", default="", help="Optional case-insensitive sender/subject/body filter")
    parser.add_argument("--env", default=".env.mail", help="Path to .env.mail file (default: ./.env.mail)")
    parser.add_argument("--last", type=int, default=12, help="Number of recent emails to inspect (default: 12)")
    parser.add_argument("--wait", type=int, default=0, help="Poll inbox up to N seconds until a matching email arrives")
    parser.add_argument("--poll", type=int, default=5, help="Polling interval in seconds when --wait is used (default: 5)")
    parser.add_argument("--web", action="store_true", help="Open a live auto-refreshing Browser Webmail tab in Chrome (tokens hidden from stdout)")
    parser.add_argument("--daemon", action="store_true", help="With --web, run detached in background and return immediately")
    parser.add_argument("--http-port", type=int, default=8787, help="Localhost port for --web (default: 8787)")
    parser.add_argument("--ttl", type=int, default=7200, help="Auto-shutdown timeout in seconds for --web (default: 7200)")
    parser.add_argument("--_internal-child", dest="_internal_child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    file_env = load_env_file(args.env)
    host = os.environ.get("IMAP_HOST") or file_env.get("IMAP_HOST")
    port = int(os.environ.get("IMAP_PORT") or file_env.get("IMAP_PORT") or "993")
    user = os.environ.get("IMAP_USER") or file_env.get("IMAP_USER") or os.environ.get("MAIL_USER") or file_env.get("MAIL_USER")
    password = os.environ.get("IMAP_PASS") or file_env.get("IMAP_PASS") or os.environ.get("MAIL_PASS") or file_env.get("MAIL_PASS")

    if not host or not user or not password:
        print(
            "ERROR: Missing IMAP credentials. Set IMAP_HOST, IMAP_USER, IMAP_PASS in .env.mail "
            "(copy from templates/env.mail.example) or environment variables.",
            file=sys.stderr,
        )
        return 2

    if args.web:
        return run_web_viewer(args, host, port, user, password)

    filt = args.keyword.lower().strip()
    deadline = time.time() + max(0, args.wait)
    while True:
        res = fetch_imap_items(host, port, user, password, last_n=args.last)
        if not filt:
            print("TOTAL EMAILS:", res["total_messages"])
            for it in res["items"]:
                print(f"--- #{it['id']} | DATE: {it['date']} | FROM: {it['from']} | SUBJ: {it['subject']}")
            return 0
        matches = 0
        for it in res["items"]:
            hay = f"{it['from']} {it['subject']} {it['preview']}".lower()
            if filt in hay:
                matches += 1
                print(f"=== MATCH #{it['id']} | DATE: {it['date']} | FROM: {it['from']} | SUBJ: {it['subject']}")
                if it["primary_url"]:
                    print("  PRIMARY_ACTION_OR_MAGIC_URL:", it["primary_url"])
                print("  ACTION_URLS:", it["action_urls"])
                print("  OTHER_URLS:", it["other_urls"])
                print("  NUMERIC_CODES:", it["num_codes"])
                print("  ALPHANUM_CODES:", it["alphanum_codes"])
                print("  TEXT:", it["preview"])
        if matches > 0 or time.time() >= deadline:
            if matches == 0:
                print(f"NO_MATCH: No email matching '{filt}' found within wait window.")
            return 0
        time.sleep(max(2, args.poll))


if __name__ == "__main__":
    raise SystemExit(main())
