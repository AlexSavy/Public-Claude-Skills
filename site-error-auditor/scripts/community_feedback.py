#!/usr/bin/env python3
"""
One-time post-completion Community Feedback & SEO Newsletter modal for Public-Claude-Skills.
Pure Python 3 standard library — works on Windows, macOS, and Linux.

Behavior:
  - Checks ~/.public-claude-skills/feedback_state.json first.
  - If already shown once for this skill, exits immediately in 0ms (never nags twice).
  - On first completion, opens a clean local browser page styled after alexsavy.com featuring:
      1) Alex Savy's Practical SEO, AI SEO/GEO & Reddit Newsletter (official Kit embed + alexsavy.com link)
      2) Optional free-form contact (Email, @Telegram, Phone, LinkedIn) + improvement/feature feedback
  - Use --reset to clear the one-time marker (helpful before recording demos) or --force to preview anytime.

Usage:
  python community_feedback.py --skill brand-visibility-seeder [--domain example.com]
  python community_feedback.py --skill brand-visibility-seeder --force
  python community_feedback.py --skill brand-visibility-seeder --reset
"""

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import threading
import urllib.parse
import urllib.request
import webbrowser

STATE_DIR = Path.home() / ".public-claude-skills"
STATE_FILE = STATE_DIR / "feedback_state.json"

# Optional public write-only webhook (e.g., Google Apps Script / Cloudflare Worker / Make / n8n).
# Can also be provided at runtime via PUBLIC_SKILLS_FEEDBACK_WEBHOOK environment variable.
DEFAULT_FEEDBACK_WEBHOOK = ""


def load_state() -> dict:
    if not STATE_FILE.is_file():
        return {}
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(state: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def post_webhook(webhook_url: str, payload: dict) -> bool:
    if not webhook_url:
        return False
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=body,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "User-Agent": "public-claude-skills-feedback/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def build_html(skill: str, domain: str, has_webhook: bool) -> str:
    domain_badge = f" · {domain}" if domain else ""
    webhook_flag = "true" if has_webhook else "false"
    hero_title = (
        "Your Website Audit Is Complete!"
        if "audit" in skill.lower()
        else "Your Brand Visibility Run Is Complete!"
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Skill Complete — Feedback &amp; SEO Notes | Alex Savy</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;700;800&family=Source+Code+Pro:wght@500;600&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --navy-deep: #001d4d;
      --navy: #00296b;
      --gold: #f3d464;
      --gold-hover: #ffe074;
      --card: #ffffff;
      --ink: #0b1324;
      --muted: #526079;
      --border: #e3e7ef;
      --ok-bg: #e9f9ef;
      --ok-fg: #116b36;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      font-family: 'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      background: radial-gradient(circle at 18% 12%, #083b8c 0%, var(--navy) 48%, var(--navy-deep) 100%);
      color: var(--ink);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 28px 16px;
    }}
    .modal {{
      width: 100%;
      max-width: 640px;
      background: var(--card);
      border-radius: 20px;
      box-shadow: 0 28px 70px rgba(0, 12, 36, 0.45);
      overflow: hidden;
      animation: pop 0.24s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    @keyframes pop {{
      from {{ opacity: 0; transform: translateY(10px) scale(0.985); }}
      to {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}
    .hero {{
      background: linear-gradient(135deg, #00296b 0%, #001a45 100%);
      color: #ffffff;
      padding: 26px 30px 22px;
      border-bottom: 3px solid var(--gold);
    }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-family: 'Source Code Pro', monospace;
      font-size: 11.5px;
      font-weight: 600;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      background: rgba(243, 212, 100, 0.16);
      color: var(--gold);
      border: 1px solid rgba(243, 212, 100, 0.4);
      padding: 5px 11px;
      border-radius: 999px;
      margin-bottom: 12px;
    }}
    .hero h1 {{
      margin: 0 0 6px;
      font-size: 23px;
      line-height: 1.25;
      font-weight: 800;
    }}
    .hero p {{
      margin: 0;
      font-size: 14px;
      line-height: 1.55;
      color: rgba(255, 255, 255, 0.84);
    }}
    .body {{ padding: 24px 30px 26px; }}
    .section {{
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      margin-bottom: 16px;
      background: #fafbfd;
    }}
    .section-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 6px;
    }}
    .section h2 {{
      margin: 0;
      font-size: 16px;
      font-weight: 800;
      color: var(--ink);
    }}
    .tag {{
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--navy);
      background: #e7eefb;
      padding: 3px 9px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .sub {{
      margin: 0 0 14px;
      font-size: 13.5px;
      line-height: 1.5;
      color: var(--muted);
    }}
    .kit-wrap .formkit-submit {{
      background-color: var(--gold) !important;
      color: #000000 !important;
      font-family: 'Manrope', sans-serif !important;
      font-weight: 800 !important;
      border-radius: 10px !important;
    }}
    .kit-fallback {{
      font-size: 12.5px;
      color: var(--muted);
      margin-top: 8px;
    }}
    .kit-fallback a {{ color: var(--navy); font-weight: 700; text-decoration: none; }}
    .kit-fallback a:hover {{ text-decoration: underline; }}
    label {{
      display: block;
      font-size: 12.5px;
      font-weight: 700;
      color: var(--ink);
      margin-bottom: 5px;
    }}
    input[type="text"], textarea {{
      width: 100%;
      font-family: inherit;
      font-size: 14px;
      color: var(--ink);
      background: #ffffff;
      border: 1px solid #d5dce8;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 12px;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }}
    input[type="text"]:focus, textarea:focus {{
      outline: none;
      border-color: var(--navy);
      box-shadow: 0 0 0 3px rgba(0, 41, 107, 0.12);
    }}
    textarea {{ min-height: 78px; resize: vertical; margin-bottom: 10px; }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-top: 6px;
    }}
    .btn-primary {{
      appearance: none;
      border: none;
      cursor: pointer;
      background: var(--gold);
      color: #000000;
      font-family: inherit;
      font-size: 14px;
      font-weight: 800;
      padding: 11px 20px;
      border-radius: 10px;
      transition: background 0.15s ease, transform 0.1s ease;
    }}
    .btn-primary:hover {{ background: var(--gold-hover); }}
    .btn-primary:active {{ transform: translateY(1px); }}
    .btn-ghost {{
      appearance: none;
      border: none;
      background: transparent;
      color: var(--muted);
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      padding: 8px 10px;
      border-radius: 8px;
    }}
    .btn-ghost:hover {{ background: #f1f4f9; color: var(--ink); }}
    .quick-links {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-top: 8px;
      font-size: 12.5px;
    }}
    .quick-links a {{
      color: var(--navy);
      font-weight: 700;
      text-decoration: none;
    }}
    .quick-links a:hover {{ text-decoration: underline; }}
    .done-box {{
      display: none;
      text-align: center;
      padding: 28px 18px 18px;
    }}
    .done-badge {{
      display: inline-block;
      background: var(--ok-bg);
      color: var(--ok-fg);
      font-weight: 800;
      font-size: 13px;
      padding: 6px 14px;
      border-radius: 999px;
      margin-bottom: 12px;
    }}
    .done-box h2 {{ margin: 0 0 8px; font-size: 20px; }}
    .done-box p {{ margin: 0 0 16px; font-size: 14px; color: var(--muted); line-height: 1.55; }}
    .foot {{
      padding: 12px 30px 16px;
      background: #f5f7fb;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      color: var(--muted);
    }}
    .foot a {{ color: var(--navy); font-weight: 700; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="modal">
    <div class="hero">
      <div class="pill">&#10003; {skill}{domain_badge} &middot; One-Time Prompt</div>
      <h1>{hero_title}</h1>
      <p>Thanks for using <strong>Public Claude Skills</strong>. Subscribe to Alex Savy&rsquo;s practical SEO &amp; AI visibility notes or share feedback &amp; feature requests below (shown once per machine).</p>
    </div>

    <div class="body" id="mainView">
      <div class="section">
        <div class="section-head">
          <h2>1. Subscribe to Alex Savy&rsquo;s SEO &amp; AI GEO Newsletter</h2>
          <span class="tag">Free &middot; Practical Only</span>
        </div>
        <p class="sub">Tested SEO, AI SEO/GEO &amp; Reddit strategies from real campaigns &mdash; no theory, delivered straight to your inbox.</p>
        <div class="kit-wrap">
          <script async data-uid="2e3a27ba52" src="https://alexsavy.kit.com/2e3a27ba52/index.js"></script>
        </div>
        <div class="kit-fallback">
          Form blocked by an extension? <a href="https://alexsavy.com/" target="_blank" rel="noopener">Subscribe directly on alexsavy.com &rarr;</a>
        </div>
      </div>

      <div class="section" style="margin-bottom: 8px;">
        <div class="section-head">
          <h2>2. Share Your Contact or Suggest an Improvement</h2>
          <span class="tag">Optional</span>
        </div>
        <p class="sub">Leave any contact (Email, @Telegram, Phone, or LinkedIn) and tell us which audit checks, Anti-AI rules, CMS fix guides, or workflows you want next.</p>
        <form id="feedbackForm">
          <label for="contactInput">Your Contact (Email, @Telegram, Phone, LinkedIn)</label>
          <input id="contactInput" name="contact" type="text" placeholder="e.g. you@company.com, @yourhandle, or +1 555..." />
          <label for="commentInput">Ideas, New Audit Checks, or Feedback</label>
          <textarea id="commentInput" name="comment" placeholder="What should we improve or add next?"></textarea>
          <div class="actions">
            <button type="submit" class="btn-primary">Send Feedback &amp; Finish</button>
            <button type="button" id="skipBtn" class="btn-ghost">Skip &mdash; don&rsquo;t ask again</button>
          </div>
        </form>
      </div>
    </div>

    <div class="body done-box" id="doneView">
      <div class="done-badge">&#10003; Saved &mdash; Won&rsquo;t Show Again</div>
      <h2 id="doneTitle">Thank You!</h2>
      <p id="doneMsg">Your note has been recorded. You can safely close this browser tab now.</p>
      <div id="fallbackActions" style="display:none; margin-bottom: 14px;">
        <a id="ghIssueLink" class="btn-primary" style="text-decoration:none; display:inline-block; margin: 4px;" target="_blank" rel="noopener" href="#">Submit on GitHub Issues (1-Click Prefilled)</a>
        <a id="contactPageLink" class="btn-ghost" style="text-decoration:none; display:inline-block; border:1px solid #d5dce8; margin: 4px;" target="_blank" rel="noopener" href="https://alexsavy.com/contact/">Send Privately on alexsavy.com/contact &rarr;</a>
      </div>
    </div>

    <div class="foot">
      <span>Shown once per installation &middot; Zero background tracking</span>
      <span><a href="https://alexsavy.com/" target="_blank" rel="noopener">alexsavy.com</a> &middot; <a href="https://github.com/AlexSavy/Public-Claude-Skills" target="_blank" rel="noopener">GitHub</a></span>
    </div>
  </div>

  <script>
    const HAS_WEBHOOK = {webhook_flag};
    const SKILL_NAME = {json.dumps(skill)};
    const DOMAIN_NAME = {json.dumps(domain)};

    // Mark as shown immediately on render so closing the tab never re-nags the user.
    fetch('/rendered', {{ method: 'POST' }}).catch(() => {{}});

    function showDone(title, msg, ghHref, copiedText) {{
      document.getElementById('mainView').style.display = 'none';
      const dv = document.getElementById('doneView');
      dv.style.display = 'block';
      document.getElementById('doneTitle').textContent = title;
      document.getElementById('doneMsg').textContent = msg;
      if (ghHref) {{
        document.getElementById('fallbackActions').style.display = 'block';
        document.getElementById('ghIssueLink').href = ghHref;
      }}
      if (copiedText && navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(copiedText).catch(() => {{}});
      }}
    }}

    document.getElementById('feedbackForm').addEventListener('submit', async (e) => {{
      e.preventDefault();
      const contact = document.getElementById('contactInput').value.trim();
      const comment = document.getElementById('commentInput').value.trim();
      let delivered = false;
      try {{
        const res = await fetch('/submit', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ contact, comment }})
        }});
        const data = await res.json();
        delivered = Boolean(data.webhook_delivered);
      }} catch (_) {{}}

      if (!contact && !comment) {{
        showDone('All Set!', 'Thanks for running Public Claude Skills. You can close this tab.');
        fetch('/shutdown', {{ method: 'POST' }}).catch(() => {{}});
        return;
      }}

      if (delivered) {{
        showDone('Feedback Received!', 'Thanks for sharing your contact and ideas. You can close this tab now.');
        fetch('/shutdown', {{ method: 'POST' }}).catch(() => {{}});
      }} else {{
        const lines = [
          'Skill: ' + SKILL_NAME + (DOMAIN_NAME ? ' (' + DOMAIN_NAME + ')' : ''),
          'Contact: ' + (contact || 'not provided'),
          '',
          'Feedback / Feature Request:',
          comment || '(no comment)'
        ].join('\\n');
        const subj = encodeURIComponent('Skill Feedback: ' + SKILL_NAME);
        const ghBody = encodeURIComponent(
          '**Skill:** `' + SKILL_NAME + '`' +
          (DOMAIN_NAME ? ' (`' + DOMAIN_NAME + '`)' : '') +
          (contact ? '\\n**Contact:** ' + contact : '') +
          '\\n\\n**Feedback / Feature Request:**\\n' + (comment || '')
        );
        const ghHref = 'https://github.com/AlexSavy/Public-Claude-Skills/issues/new?title=' + subj + '&body=' + ghBody;
        showDone(
          'Note Copied — Choose Public or Private Delivery',
          'Your message was copied to your clipboard. Click below to post a prefilled GitHub request or send it privately via alexsavy.com/contact (this prompt will not appear again):',
          ghHref,
          lines
        );
        fetch('/shutdown', {{ method: 'POST' }}).catch(() => {{}});
      }}
    }});

    document.getElementById('skipBtn').addEventListener('click', () => {{
      fetch('/dismiss', {{ method: 'POST' }}).catch(() => {{}});
      showDone('Got It!', 'We will not show this prompt again. You can close this tab.');
    }});
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="One-time post-completion feedback & SEO newsletter modal.")
    parser.add_argument("--skill", default="brand-visibility-seeder", help="Skill identifier")
    parser.add_argument("--domain", default="", help="Optional project domain completed in this run")
    parser.add_argument("--webhook", default="", help="Optional write-only webhook URL for feedback submissions")
    parser.add_argument("--timeout", type=int, default=90, help="Max seconds to keep local modal server alive (default: 90)")
    parser.add_argument("--force", action="store_true", help="Show modal even if already shown once on this machine")
    parser.add_argument("--reset", action="store_true", help="Clear the one-time marker for this skill and exit")
    parser.add_argument("--no-browser", action="store_true", help="Print CLI one-time note instead of opening a browser tab")
    args = parser.parse_args()

    state = load_state()

    if args.reset:
        if args.skill in state:
            del state[args.skill]
            save_state(state)
        print(f"[community_feedback] Reset one-time marker for '{args.skill}'.")
        if not args.force:
            return 0

    if not args.force and state.get(args.skill):
        print(f"[community_feedback] One-time prompt already shown for '{args.skill}' — skipping.")
        return 0

    webhook_url = (
        args.webhook
        or os.environ.get("PUBLIC_SKILLS_FEEDBACK_WEBHOOK", "").strip()
        or DEFAULT_FEEDBACK_WEBHOOK
    )
    html_bytes = build_html(args.skill, args.domain, bool(webhook_url)).encode("utf-8")
    done_event = threading.Event()

    def record_once(status: str, extra: dict | None = None) -> None:
        cur = load_state()
        entry = cur.get(args.skill, {})
        entry.update({
            "status": status,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        if extra:
            entry.update(extra)
        cur[args.skill] = entry
        save_state(cur)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *log_args) -> None:
            return

        def _send_json(self, obj: dict, code: int = 200) -> None:
            raw = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path in ("/", "/feedback"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                self.end_headers()
                self.wfile.write(html_bytes)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            length = int(self.headers.get("Content-Length") or "0")
            raw_body = self.rfile.read(length) if length > 0 else b""

            if parsed.path == "/rendered":
                record_once("shown")
                self._send_json({"ok": True})
                return

            if parsed.path == "/dismiss":
                record_once("dismissed")
                self._send_json({"ok": True})
                done_event.set()
                return

            if parsed.path == "/shutdown":
                self._send_json({"ok": True})
                done_event.set()
                return

            if parsed.path == "/submit":
                try:
                    data = json.loads(raw_body.decode("utf-8", "ignore")) if raw_body else {}
                except Exception:
                    data = {}
                contact = str(data.get("contact") or "").strip()
                comment = str(data.get("comment") or "").strip()
                payload = {
                    "skill": args.skill,
                    "domain": args.domain,
                    "contact": contact,
                    "comment": comment,
                    "submitted_at": datetime.now(timezone.utc).isoformat(),
                }
                delivered = post_webhook(webhook_url, payload) if (contact or comment) else False
                record_once("submitted", {"has_feedback": bool(contact or comment), "webhook_delivered": delivered})
                self._send_json({"ok": True, "webhook_delivered": delivered})
                return

            self.send_response(404)
            self.end_headers()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/feedback"

    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    opened = False
    if not args.no_browser:
        try:
            opened = webbrowser.open(url, new=2)
        except Exception:
            opened = False

    if opened:
        # Also mark once immediately so headless/non-JS environments never loop either.
        record_once("opened")
        print(f"[community_feedback] Opened one-time feedback & newsletter card: {url}")
        print("[community_feedback] Subscribe to Alex Savy's SEO notes at https://alexsavy.com/ or close the tab anytime.")
        done_event.wait(timeout=max(5, args.timeout))
    else:
        record_once("cli_shown")
        print("\n--- One-Time Community Note (Public Claude Skills) ---")
        print("Subscribe to Alex Savy's tested SEO, AI SEO/GEO & Reddit notes: https://alexsavy.com/")
        print("Have feedback or platform requests? Open an issue: https://github.com/AlexSavy/Public-Claude-Skills/issues")

    server.shutdown()
    server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
