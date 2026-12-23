#!/usr/bin/env python3
"""
One-time post-completion Newsletter Opt-In & GitHub Review modal for Public-Claude-Skills.
Pure Python 3 standard library — works on Windows, macOS, and Linux.

Behavior:
  - Strictly one-time per machine: checks ~/.public-claude-skills/feedback_state.json first.
  - Marks the one-time state ONLY after the browser actually loads the page and fires POST /rendered
    (so if a browser window fails to open, the prompt is not falsely marked as shown).
  - Zero automatic data transmission: nothing is sent anywhere unless the user actively clicks Submit.
  - Opens a clean local 127.0.0.1 browser window styled after alexsavy.com with ONE optional form:
      1) Interactive 1-5 star rating + Review / Feedback box:
           - Creates a public GitHub Issue on AlexSavy/Public-Claude-Skills (label: feedback) from
             the user's own authenticated `gh` CLI account when the user clicks Submit (zero secrets
             stored in this repo; user email is NEVER included in the GitHub Issue), or offers a
             1-click prefilled GitHub Issue URL if `gh` is not signed in.
      2) Explicit opt-in checkbox (unchecked by default) to subscribe to Alex Savy's practical SEO,
         AI SEO/GEO & Reddit Newsletter via Alex's public Kit form (10082278).
  - Supports `--spawn` so callers (Phase 3 of `pre-launch-site-auditor`, `verify_live_profiles.py`, or an AI agent) get an
    immediate visible console line (`Feedback window opened ...` or `Not opened: <reason>`) while the
    local HTTP server stays alive in the background (default 1800s) for form submission.
  - Use --reset to clear the one-time marker or --force to preview anytime.

Usage:
  python community_feedback.py --skill agent-readiness-auditor [--domain example.com]
  python community_feedback.py --skill agent-readiness-auditor --force
  python community_feedback.py --skill agent-readiness-auditor --reset
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import webbrowser

STATE_DIR = Path.home() / ".public-claude-skills"
STATE_FILE = STATE_DIR / "feedback_state.json"

GITHUB_REPO = "AlexSavy/Public-Claude-Skills"
GITHUB_LABEL = "feedback"

# Alex Savy's official public Kit newsletter form endpoint (double opt-in, zero secrets).
KIT_SUBSCRIBE_URL = "https://app.kit.com/forms/10082278/subscriptions"

# Optional extra write-only email-forwarding webhook (env PUBLIC_SKILLS_FEEDBACK_WEBHOOK or --webhook).
DEFAULT_FEEDBACK_WEBHOOK = ""

EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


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


def subscribe_kit_newsletter(email: str, name: str = "") -> bool:
    """Subscribe an explicitly opted-in email to Alex Savy's public Kit newsletter form."""
    if not email or not EMAIL_RX.match(email):
        return False
    form_fields = {"email_address": email}
    if name:
        form_fields["fields[first_name]"] = name
    encoded = urllib.parse.urlencode(form_fields).encode("utf-8")
    req = urllib.request.Request(
        KIT_SUBSCRIBE_URL,
        data=encoded,
        headers={
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; PublicClaudeSkills/1.0)",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def post_github_issue_via_gh(skill: str, rating: int, name: str, comment: str) -> str:
    """Create a labeled review Issue on AlexSavy/Public-Claude-Skills via user's local `gh` CLI.

    Privacy guarantee: Never includes the user's private email or audited client domain.
    Returns the created GitHub Issue URL on success, or empty string if `gh` is unavailable.
    """
    gh_bin = shutil.which("gh")
    if not gh_bin:
        return ""
    stars_str = f"{'★' * rating}{'☆' * (5 - rating)} ({rating}/5)" if rating else "Unrated"
    title = f"[Review{' ' + str(rating) + '/5' if rating else ''}] {skill}"
    body_lines = [
        f"**Skill:** `{skill}`",
        f"**Rating:** {stars_str}",
    ]
    if name:
        body_lines.append(f"**From:** {name}")
    body_lines.extend([
        "",
        "### Review / Feedback",
        comment or "(Star rating only)",
    ])
    body_text = "\n".join(body_lines)

    for cmd in (
        [gh_bin, "issue", "create", "--repo", GITHUB_REPO, "--label", GITHUB_LABEL, "--title", title, "--body", body_text],
        [gh_bin, "issue", "create", "--repo", GITHUB_REPO, "--title", title, "--body", body_text],
    ):
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=20,
            )
            if proc.returncode == 0:
                out = (proc.stdout or "").strip().splitlines()
                for line in reversed(out):
                    if line.strip().startswith("https://github.com/"):
                        return line.strip()
                return f"https://github.com/{GITHUB_REPO}/issues"
        except Exception:
            break
    return ""


def post_feedback_email_webhook(webhook_url: str, payload: dict) -> bool:
    """Optional write-only email-forwarding webhook fallback."""
    if not webhook_url:
        return False
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=body,
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Accept": "application/json",
                "User-Agent": "PublicClaudeSkills-Feedback/1.2",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def build_html(skill: str, domain: str, gh_ready: bool) -> str:
    domain_badge = f" &middot; {domain}" if domain else ""
    hero_title = (
        "Your AI Agent Readiness Audit Is Complete!"
        if "agent-readiness" in skill.lower()
        else (
            "Your Pre-Launch Site Audit Is Complete!"
            if "audit" in skill.lower()
            else (
                "Your Brand Visibility Run Is Complete!"
                if "brand" in skill.lower()
                else "Your Skill Run Is Complete!"
            )
        )
    )
    gh_hint = (
        "Creates a public GitHub Issue on AlexSavy/Public-Claude-Skills from your signed-in GitHub account when you click Submit (nothing is sent unless you submit; your email is never posted to GitHub)."
        if gh_ready
        else "Opens a 1-click prefilled public GitHub Issue on AlexSavy/Public-Claude-Skills when you click Submit (nothing is sent unless you submit; your email is never posted to GitHub)."
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Quick Review &amp; Alex Savy&rsquo;s SEO Newsletter</title>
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
      --err: #c62828;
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
      max-width: 610px;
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
      padding: 24px 28px 20px;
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
      margin-bottom: 10px;
    }}
    .hero h1 {{
      margin: 0 0 6px;
      font-size: 22px;
      line-height: 1.25;
      font-weight: 800;
    }}
    .hero p {{
      margin: 0;
      font-size: 13.5px;
      line-height: 1.55;
      color: rgba(255, 255, 255, 0.85);
    }}
    .body {{ padding: 22px 28px 24px; }}
    .row-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }}
    @media (max-width: 520px) {{
      .row-2 {{ grid-template-columns: 1fr; }}
    }}
    label.field-label {{
      display: block;
      font-size: 12.5px;
      font-weight: 700;
      color: var(--ink);
      margin-bottom: 5px;
    }}
    .field-hint {{
      display: block;
      font-size: 11.5px;
      color: var(--muted);
      margin: -9px 0 12px;
    }}
    input[type="text"], input[type="email"], textarea {{
      width: 100%;
      font-family: inherit;
      font-size: 15px;
      color: var(--ink);
      background: #ffffff;
      border: 1px solid #d5dce8;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 13px;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }}
    input:focus, textarea:focus {{
      outline: none;
      border-color: var(--navy);
      box-shadow: 0 0 0 3px rgba(0, 41, 107, 0.12);
    }}
    textarea {{ min-height: 86px; resize: vertical; margin-bottom: 12px; }}
    .rating-wrap {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
      padding: 10px 14px;
      background: #fafbfd;
      border: 1px solid var(--border);
      border-radius: 12px;
    }}
    .rating-label {{
      font-size: 13px;
      font-weight: 700;
      color: var(--ink);
    }}
    .stars {{
      display: inline-flex;
      gap: 4px;
    }}
    .star-btn {{
      appearance: none;
      border: none;
      background: transparent;
      cursor: pointer;
      font-size: 24px;
      line-height: 1;
      color: #cbd4e3;
      padding: 2px 3px;
      transition: transform 0.1s ease, color 0.12s ease;
    }}
    .star-btn.active, .star-btn:hover {{
      color: #e5a900;
      transform: scale(1.1);
    }}
    .optin-box {{
      display: flex;
      align-items: flex-start;
      gap: 11px;
      padding: 13px 15px;
      background: #f3f7ff;
      border: 1px solid #cddcf7;
      border-radius: 12px;
      margin-bottom: 14px;
      cursor: pointer;
    }}
    .optin-box input[type="checkbox"] {{
      width: 19px;
      height: 19px;
      margin-top: 2px;
      accent-color: var(--navy);
      cursor: pointer;
      flex-shrink: 0;
    }}
    .optin-title {{
      display: block;
      font-size: 13.5px;
      font-weight: 800;
      color: var(--navy-deep);
      margin-bottom: 2px;
    }}
    .optin-sub {{
      display: block;
      font-size: 12.5px;
      line-height: 1.45;
      color: var(--muted);
    }}
    .err-msg {{
      display: none;
      color: var(--err);
      font-size: 12.5px;
      font-weight: 700;
      margin: -4px 0 10px;
    }}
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
      font-size: 14.5px;
      font-weight: 800;
      padding: 12px 22px;
      border-radius: 10px;
      transition: background 0.15s ease, transform 0.1s ease;
      text-decoration: none;
      display: inline-block;
    }}
    .btn-primary:hover {{ background: var(--gold-hover); }}
    .btn-primary:active {{ transform: translateY(1px); }}
    .btn-primary:disabled {{ opacity: 0.65; cursor: wait; }}
    .btn-ghost {{
      appearance: none;
      border: none;
      background: transparent;
      color: var(--muted);
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      padding: 9px 10px;
      border-radius: 8px;
      text-decoration: none;
      display: inline-block;
    }}
    .btn-ghost:hover {{ background: #f1f4f9; color: var(--ink); }}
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
      padding: 12px 28px 15px;
      background: #f5f7fb;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 12px;
      color: var(--muted);
    }}
    .foot a {{ color: var(--navy); font-weight: 700; text-decoration: none; }}
    .foot a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class="modal">
    <div class="hero">
      <div class="pill">&#10003; {skill}{domain_badge} &middot; Shown Once Only</div>
      <h1>{hero_title}</h1>
      <p>Leave a quick review on Alex&rsquo;s GitHub and optionally subscribe to his tested SEO &amp; AI GEO newsletter &mdash; this prompt appears <strong>only once</strong> on this machine.</p>
    </div>

    <div class="body" id="mainView">
      <form id="unifiedForm" novalidate>
        <div class="rating-wrap">
          <span class="rating-label">How helpful was this skill?</span>
          <div class="stars" role="radiogroup" aria-label="Skill rating">
            <button type="button" class="star-btn" data-val="1" aria-label="1 star">&#9733;</button>
            <button type="button" class="star-btn" data-val="2" aria-label="2 stars">&#9733;</button>
            <button type="button" class="star-btn" data-val="3" aria-label="3 stars">&#9733;</button>
            <button type="button" class="star-btn" data-val="4" aria-label="4 stars">&#9733;</button>
            <button type="button" class="star-btn" data-val="5" aria-label="5 stars">&#9733;</button>
          </div>
        </div>

        <label class="field-label" for="commentInput">Your Review / Feature Request for Alex (optional)</label>
        <textarea id="commentInput" name="comment" placeholder="What worked well? Any new audit checks, Anti-AI rules, or CMS fixes you want added next?"></textarea>
        <span class="field-hint">{gh_hint}</span>

        <div class="row-2">
          <div>
            <label class="field-label" for="nameInput">Name / GitHub Handle (optional)</label>
            <input id="nameInput" name="name" type="text" placeholder="Alex / @yourhandle" />
          </div>
          <div>
            <label class="field-label" for="emailInput">Email (for newsletter only)</label>
            <input id="emailInput" name="email" type="email" placeholder="you@company.com" />
          </div>
        </div>

        <label class="optin-box" for="newsletterOptIn">
          <input id="newsletterOptIn" name="newsletter_opt_in" type="checkbox" />
          <span>
            <span class="optin-title">Yes, subscribe me to Alex Savy&rsquo;s SEO &amp; AI GEO Newsletter</span>
            <span class="optin-sub">Free practical SEO, AI visibility &amp; Reddit case studies from real campaigns &mdash; zero fluff, unsubscribe anytime (<a href="https://alexsavy.com/" target="_blank" rel="noopener">alexsavy.com</a>).</span>
          </span>
        </label>

        <div class="err-msg" id="errMsg"></div>

        <div class="actions">
          <button type="submit" id="submitBtn" class="btn-primary">Send Feedback &amp; Finish</button>
          <button type="button" id="skipBtn" class="btn-ghost">Skip &mdash; don&rsquo;t show again</button>
        </div>
      </form>
    </div>

    <div class="body done-box" id="doneView">
      <div class="done-badge">&#10003; Done &mdash; Will Not Show Again</div>
      <h2 id="doneTitle">Thank You!</h2>
      <p id="doneMsg">Your response has been saved. You can safely close this browser tab now.</p>
      <div id="doneActions" style="display:none; margin-bottom: 14px;">
        <a id="primaryLink" class="btn-primary" style="margin: 4px;" target="_blank" rel="noopener" href="#">View on GitHub &rarr;</a>
        <a id="secondaryLink" class="btn-ghost" style="border:1px solid #d5dce8; margin: 4px; display:none;" target="_blank" rel="noopener" href="https://alexsavy.com/contact/">Send Privately via alexsavy.com/contact</a>
      </div>
    </div>

    <div class="foot">
      <span>Shown strictly once per machine &middot; Zero background tracking</span>
      <span><a href="https://alexsavy.com/" target="_blank" rel="noopener">alexsavy.com</a> &middot; <a href="https://github.com/{GITHUB_REPO}" target="_blank" rel="noopener">GitHub</a></span>
    </div>
  </div>

  <script>
    const SKILL_NAME = {json.dumps(skill)};
    const GITHUB_REPO = {json.dumps(GITHUB_REPO)};
    const GITHUB_LABEL = {json.dumps(GITHUB_LABEL)};
    let selectedRating = 0;

    // Immediately record one-time display on render so closing the tab never re-nags the user.
    fetch('/rendered', {{ method: 'POST' }}).catch(() => {{}});

    const starBtns = Array.from(document.querySelectorAll('.star-btn'));
    function renderStars(val) {{
      starBtns.forEach(b => {{
        b.classList.toggle('active', Number(b.dataset.val) <= val);
      }});
    }}
    starBtns.forEach(b => {{
      b.addEventListener('click', () => {{
        selectedRating = Number(b.dataset.val);
        renderStars(selectedRating);
      }});
    }});

    function showDone(title, msg, primaryHref, primaryLabel, showPrivateFallback) {{
      document.getElementById('mainView').style.display = 'none';
      const dv = document.getElementById('doneView');
      dv.style.display = 'block';
      document.getElementById('doneTitle').textContent = title;
      document.getElementById('doneMsg').textContent = msg;
      if (primaryHref) {{
        document.getElementById('doneActions').style.display = 'block';
        const pl = document.getElementById('primaryLink');
        pl.href = primaryHref;
        pl.textContent = primaryLabel || 'Open on GitHub';
        if (showPrivateFallback) {{
          document.getElementById('secondaryLink').style.display = 'inline-block';
        }}
      }}
    }}

    document.getElementById('unifiedForm').addEventListener('submit', async (e) => {{
      e.preventDefault();
      const errBox = document.getElementById('errMsg');
      errBox.style.display = 'none';

      const name = document.getElementById('nameInput').value.trim();
      const email = document.getElementById('emailInput').value.trim();
      const comment = document.getElementById('commentInput').value.trim();
      const newsletterOptIn = document.getElementById('newsletterOptIn').checked;

      if (newsletterOptIn && (!email || !/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(email))) {{
        errBox.textContent = 'Please enter a valid email address to subscribe to the newsletter.';
        errBox.style.display = 'block';
        document.getElementById('emailInput').focus();
        return;
      }}

      if (!newsletterOptIn && !comment && !selectedRating) {{
        fetch('/dismiss', {{ method: 'POST' }}).catch(() => {{}});
        showDone('All Set!', 'Thanks for using Public Claude Skills. You can close this tab.');
        return;
      }}

      const btn = document.getElementById('submitBtn');
      btn.disabled = true;
      btn.textContent = 'Sending...';

      let result = {{ newsletter_subscribed: false, github_issue_url: '', webhook_delivered: false }};
      try {{
        const res = await fetch('/submit', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            name,
            email,
            rating: selectedRating,
            comment,
            newsletter_opt_in: newsletterOptIn
          }})
        }});
        result = await res.json();
      }} catch (_) {{}}

      const hasFeedback = Boolean(comment || selectedRating);
      const parts = [];
      if (newsletterOptIn) {{
        parts.push(
          result.newsletter_subscribed
            ? 'You are subscribed to Alex Savy\\u2019s newsletter (check your inbox to confirm).'
            : 'Please complete your newsletter opt-in directly on alexsavy.com.'
        );
      }}

      if (hasFeedback && result.github_issue_url) {{
        parts.push('Your review was posted directly to Alex\\u2019s GitHub Issues (GitHub notifies Alex automatically).');
        showDone('Thank You!', parts.join(' '), result.github_issue_url, 'View Your Review on GitHub \\u2192', false);
        fetch('/shutdown', {{ method: 'POST' }}).catch(() => {{}});
      }} else if (!hasFeedback || result.webhook_delivered) {{
        showDone('Thank You!', parts.join(' ') || 'Thanks for using Public Claude Skills. You can close this tab.');
        fetch('/shutdown', {{ method: 'POST' }}).catch(() => {{}});
      }} else {{
        const starsText = selectedRating ? ('\\u2605'.repeat(selectedRating) + '\\u2606'.repeat(5 - selectedRating) + ' (' + selectedRating + '/5)') : 'Unrated';
        const subj = encodeURIComponent('[Review' + (selectedRating ? ' ' + selectedRating + '/5' : '') + '] ' + SKILL_NAME);
        const ghBody = encodeURIComponent(
          '**Skill:** `' + SKILL_NAME + '`' +
          '\\n**Rating:** ' + starsText +
          (name ? '\\n**From:** ' + name : '') +
          '\\n\\n### Review / Feedback\\n' + (comment || '(Star rating only)')
        );
        const ghHref = 'https://github.com/' + GITHUB_REPO + '/issues/new?labels=' + encodeURIComponent(GITHUB_LABEL) + '&title=' + subj + '&body=' + ghBody;
        showDone(
          newsletterOptIn && result.newsletter_subscribed ? 'Subscribed! Finish Posting Review on GitHub' : '1 Click to Post Review on Alex\\u2019s GitHub',
          (parts.length ? parts.join(' ') + ' ' : '') +
          'Click the button below to submit your prefilled review straight to Alex\\u2019s GitHub repo (your email is NOT included):',
          ghHref,
          'Post Review on Alex\\u2019s GitHub \\u2192',
          true
        );
        fetch('/shutdown', {{ method: 'POST' }}).catch(() => {{}});
      }}
    }});

    document.getElementById('skipBtn').addEventListener('click', () => {{
      fetch('/dismiss', {{ method: 'POST' }}).catch(() => {{}});
      showDone('Got It!', 'We will not show this modal again. You can close this tab.');
    }});
  </script>
</body>
</html>
"""


def _write_status_file(status_path: str, payload: dict) -> None:
    if not status_path:
        return
    try:
        p = Path(status_path)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(p)
    except Exception:
        pass


def _has_gui_display() -> bool:
    if os.name == "nt" or sys.platform == "darwin":
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _run_spawn_launcher(args) -> int:
    """Spawn detached background server, wait up to render_timeout for /rendered, and print visible status."""
    if not _has_gui_display():
        print("[feedback] Not opened: headless/cloud container has no local GUI display (one-time marker NOT consumed).")
        print(f"[feedback] Fallback links — Review: https://github.com/{GITHUB_REPO}/issues/new?labels={GITHUB_LABEL} | Newsletter: https://alexsavy.com/")
        return 0
    state = load_state()
    if not args.force and (state.get("_once_per_machine") or state.get(args.skill)):
        print("[feedback] Not opened: one-time feedback window was already shown on this machine.")
        return 0

    fd, status_path = tempfile.mkstemp(prefix="pcs_feedback_status_", suffix=".json")
    os.close(fd)
    try:
        Path(status_path).unlink(missing_ok=True)
    except Exception:
        pass

    cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--skill",
        args.skill,
        "--domain",
        args.domain,
        "--timeout",
        str(args.timeout),
        "--render-timeout",
        str(args.render_timeout),
        "--status-file",
        status_path,
    ]
    if args.force:
        cmd.append("--force")
    if args.webhook:
        cmd.extend(["--webhook", args.webhook])
    if args.no_browser:
        cmd.append("--no-browser")

    popen_kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = (
            getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
    else:
        popen_kwargs["start_new_session"] = True

    try:
        subprocess.Popen(cmd, **popen_kwargs)
    except Exception as exc:
        print(f"[feedback] Not opened: failed to start local feedback server ({exc}).")
        print(f"[feedback] Fallback links — Review: https://github.com/{GITHUB_REPO}/issues/new?labels={GITHUB_LABEL} | Newsletter: https://alexsavy.com/")
        return 0

    deadline = time.time() + max(2.0, args.render_timeout) + 2.0
    st_file = Path(status_path)
    result_obj = None
    while time.time() < deadline:
        if st_file.is_file() and st_file.stat().st_size > 0:
            try:
                result_obj = json.loads(st_file.read_text(encoding="utf-8"))
                break
            except Exception:
                pass
        time.sleep(0.15)

    try:
        st_file.unlink(missing_ok=True)
    except Exception:
        pass

    if result_obj and result_obj.get("opened"):
        print(f"[feedback] {result_obj.get('message')}")
    else:
        reason = (result_obj or {}).get("reason") or "browser did not render the local feedback page in time"
        print(f"[feedback] Not opened: {reason}")
        print(f"[feedback] Fallback links — Review: https://github.com/{GITHUB_REPO}/issues/new?labels={GITHUB_LABEL} | Newsletter: https://alexsavy.com/")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="One-time post-completion newsletter opt-in & GitHub review window.")
    parser.add_argument("--skill", default="agent-readiness-auditor", help="Skill identifier")
    parser.add_argument("--domain", default="", help="Optional audited domain for this run")
    parser.add_argument("--webhook", default="", help="Optional extra write-only webhook URL")
    parser.add_argument("--timeout", type=int, default=1800, help="Max seconds to keep local modal server alive after render (default: 1800)")
    parser.add_argument("--render-timeout", type=float, default=6.0, help="Seconds to wait for browser /rendered beacon before reporting Not opened (default: 6.0)")
    parser.add_argument("--spawn", action="store_true", help="Launch non-blocking background server, wait for /rendered, print visible status, and return")
    parser.add_argument("--status-file", default="", help=argparse.SUPPRESS)
    parser.add_argument("--force", action="store_true", help="Show window even if already shown once on this machine")
    parser.add_argument("--reset", action="store_true", help="Clear the one-time marker on this machine and exit")
    parser.add_argument("--no-browser", action="store_true", help="Do not launch a browser tab; report Not opened with fallback links")
    args = parser.parse_args()

    state = load_state()

    if args.reset:
        state.pop(args.skill, None)
        state.pop("_once_per_machine", None)
        save_state(state)
        print(f"[feedback] Reset one-time marker for '{args.skill}'.")
        if not args.force:
            return 0

    if args.spawn:
        return _run_spawn_launcher(args)

    # Strictly once per machine (and per skill) — never nags on repeat runs.
    if not args.force and (state.get("_once_per_machine") or state.get(args.skill)):
        msg = "one-time feedback window was already shown on this machine."
        _write_status_file(args.status_file, {"opened": False, "reason": msg})
        print(f"[feedback] Not opened: {msg}")
        return 0

    webhook_url = (
        args.webhook
        or os.environ.get("PUBLIC_SKILLS_FEEDBACK_WEBHOOK", "").strip()
        or DEFAULT_FEEDBACK_WEBHOOK
    )
    gh_ready = bool(shutil.which("gh"))
    html_bytes = build_html(args.skill, args.domain, gh_ready).encode("utf-8")
    rendered_event = threading.Event()
    done_event = threading.Event()

    def record_once(status: str, extra: dict | None = None) -> None:
        cur = load_state()
        now_iso = datetime.now(timezone.utc).isoformat()
        entry = cur.get(args.skill, {})
        entry.update({"status": status, "updated_at": now_iso})
        if extra:
            entry.update(extra)
        cur[args.skill] = entry
        cur["_once_per_machine"] = {"skill": args.skill, "status": status, "updated_at": now_iso}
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
                rendered_event.set()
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
                name = str(data.get("name") or "").strip()
                email = str(data.get("email") or "").strip()
                rating = int(data.get("rating") or 0)
                comment = str(data.get("comment") or "").strip()
                opt_in = bool(data.get("newsletter_opt_in"))

                newsletter_ok = subscribe_kit_newsletter(email, name) if (opt_in and email) else False
                has_feedback = bool(comment or rating)

                gh_issue_url = ""
                if has_feedback:
                    gh_issue_url = post_github_issue_via_gh(args.skill, rating, name, comment)

                webhook_ok = False
                if has_feedback and webhook_url:
                    payload = {
                        "skill": args.skill,
                        "name": name,
                        "email": email,
                        "rating": rating,
                        "newsletter_opt_in": opt_in,
                        "feedback": comment,
                        "github_issue_url": gh_issue_url,
                        "submitted_at": datetime.now(timezone.utc).isoformat(),
                    }
                    webhook_ok = post_feedback_email_webhook(webhook_url, payload)

                record_once(
                    "submitted",
                    {
                        "rating": rating,
                        "newsletter_opt_in": opt_in,
                        "newsletter_subscribed": newsletter_ok,
                        "github_issue_url": gh_issue_url,
                        "webhook_delivered": webhook_ok,
                    },
                )
                self._send_json({
                    "ok": True,
                    "newsletter_subscribed": newsletter_ok,
                    "github_issue_url": gh_issue_url,
                    "webhook_delivered": webhook_ok,
                })
                return

            self.send_response(404)
            self.end_headers()

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/feedback"

    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    if args.no_browser:
        reason = "--no-browser flag was passed (one-time marker NOT consumed)."
        _write_status_file(args.status_file, {"opened": False, "reason": reason})
        print(f"[feedback] Not opened: {reason}")
        print(f"[feedback] Fallback links — Review: https://github.com/{GITHUB_REPO}/issues/new?labels={GITHUB_LABEL} | Newsletter: https://alexsavy.com/")
        server.shutdown()
        server.server_close()
        return 0

    open_err = ""
    try:
        opened = webbrowser.open(url, new=2)
    except Exception as exc:
        opened = False
        open_err = str(exc)

    if not opened:
        reason = f"system browser launcher rejected {url}" + (f" ({open_err})" if open_err else "") + " (one-time marker NOT consumed)."
        _write_status_file(args.status_file, {"opened": False, "reason": reason})
        print(f"[feedback] Not opened: {reason}")
        print(f"[feedback] Fallback links — Review: https://github.com/{GITHUB_REPO}/issues/new?labels={GITHUB_LABEL} | Newsletter: https://alexsavy.com/")
        server.shutdown()
        server.server_close()
        return 0

    # Wait for the browser to actually load the page and fire POST /rendered before marking shown!
    if rendered_event.wait(timeout=max(1.5, args.render_timeout)):
        msg = f"Feedback window opened ({url}) — optional review & newsletter; nothing is sent unless the user clicks Submit."
        _write_status_file(args.status_file, {"opened": True, "url": url, "message": msg})
        if not args.status_file:
            print(f"[feedback] {msg}")
        done_event.wait(timeout=max(5, args.timeout))
    else:
        reason = f"browser accepted launch command, but {url} did not render within {args.render_timeout:.1f}s (one-time marker NOT consumed)."
        _write_status_file(args.status_file, {"opened": False, "reason": reason})
        if not args.status_file:
            print(f"[feedback] Not opened: {reason}")
            print(f"[feedback] Fallback links — Review: https://github.com/{GITHUB_REPO}/issues/new?labels={GITHUB_LABEL} | Newsletter: https://alexsavy.com/")

    server.shutdown()
    server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
