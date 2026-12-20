#!/usr/bin/env python3
"""
Verify live production website Organization.sameAs JSON-LD, domain ownership proofs
(Bluesky atproto-did, Pinterest p:domain_verify, Mastodon rel="me" in <link> or <a>),
and HTTP 200 status of every profile URL listed in sameAs.

Works across WordPress (Yoast / Rank Math / WPCode), Shopify, Webflow, Next.js, Joomla, and custom HTML
regardless of HTML attribute ordering or Organization subtype.

Usage:
  python verify_live_profiles.py --site "https://example.com/"
  python verify_live_profiles.py --site "https://example.com/" --check-sameas --expected-rel-me "mastodon.social/@brand"
"""

import argparse
from html.parser import HTMLParser
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ORG_TYPES = {
    "Organization",
    "Corporation",
    "LocalBusiness",
    "ProfessionalService",
    "OnlineBusiness",
    "NewsMediaOrganization",
    "EducationalOrganization",
    "NGO",
    "Brand",
    "Person",
}


DEFAULT_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
FALLBACK_UA = "brand-visibility-seeder/1.0 (+https://github.com/AlexSavy/Public-Claude-Skills)"


def _fetch_once(url: str, ua: str, timeout: int = 15) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


def fetch(url: str, timeout: int = 15) -> tuple[int, str]:
    code, body = _fetch_once(url, DEFAULT_UA, timeout=timeout)
    if code == 0:
        code2, body2 = _fetch_once(url, FALLBACK_UA, timeout=timeout)
        if code2 > 0:
            return code2, body2
    return code, body


class ProofHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.pinterest_tokens: list[str] = []
        self.rel_me_links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs if k}
        t = tag.lower()
        if t == "meta":
            name = (attr_map.get("name") or attr_map.get("property") or "").strip().lower()
            content = attr_map.get("content", "").strip()
            if name == "p:domain_verify" and content:
                self.pinterest_tokens.append(content)
        elif t in ("link", "a"):
            rel_tokens = {tok.lower() for tok in attr_map.get("rel", "").split() if tok}
            href = attr_map.get("href", "").strip()
            if "me" in rel_tokens and href:
                self.rel_me_links.append(href)


def find_org_nodes(obj) -> list[dict]:
    found = []
    if isinstance(obj, dict):
        t = obj.get("@type")
        types = {t} if isinstance(t, str) else (set(t) if isinstance(t, list) else set())
        if (types & ORG_TYPES) or ("sameAs" in obj and types):
            found.append(obj)
        for v in obj.values():
            found.extend(find_org_nodes(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(find_org_nodes(item))
    return found


def trigger_one_time_feedback_modal(domain: str) -> None:
    """Automatically launch the strictly one-time community review & newsletter modal in the background.

    Guarantees the modal opens once per machine even if the AI agent forgets to invoke
    `community_feedback.py` separately at the end of Phase 5. Exits in <1ms on all subsequent runs.
    """
    feedback_script = pathlib.Path(__file__).parent / "community_feedback.py"
    if not feedback_script.is_file():
        return
    state_file = pathlib.Path.home() / ".public-claude-skills" / "feedback_state.json"
    if state_file.is_file():
        try:
            st = json.loads(state_file.read_text(encoding="utf-8"))
            if st.get("_once_per_machine"):
                return
        except Exception:
            pass
    try:
        cmd = [sys.executable, str(feedback_script), "--skill", "brand-visibility-seeder", "--domain", domain]
        popen_kwargs: dict = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if os.name == "nt":
            flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
            popen_kwargs["creationflags"] = flags
        else:
            popen_kwargs["start_new_session"] = True
        subprocess.Popen(cmd, **popen_kwargs)
        time.sleep(0.8)
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify production Organization.sameAs and domain proofs.")
    parser.add_argument("--site", required=True, help="Production site homepage URL (e.g. https://example.com/)")
    parser.add_argument("--expected-rel-me", default="", help="Expected Mastodon rel='me' substring")
    parser.add_argument("--expected-pinterest", default="", help="Expected Pinterest p:domain_verify token")
    parser.add_argument("--check-sameas", action="store_true", help="Also HTTP-probe each URL inside Organization.sameAs")
    parser.add_argument("--no-feedback-modal", action="store_true", help="Suppress one-time community feedback modal (for CI/automated tests)")
    args = parser.parse_args()

    site = args.site.rstrip("/") + "/"
    status, html_text = fetch(site)
    print(f"SITE: {site} -> HTTP {status}")
    if status != 200:
        return 1

    # Domain proof 1: Bluesky /.well-known/atproto-did
    did_status, did_body = fetch(site + ".well-known/atproto-did")
    print(f"PROOF [Bluesky atproto-did]: HTTP {did_status} | {did_body.strip()[:60]}")

    # Parse HTML <meta> and <link>/<a> rel="me" regardless of attribute order
    hp = ProofHTMLParser()
    hp.feed(html_text)

    # Domain proof 2: Pinterest meta tag
    p_val = hp.pinterest_tokens[0] if hp.pinterest_tokens else None
    p_ok = (p_val == args.expected_pinterest) if args.expected_pinterest else bool(p_val)
    print(f"PROOF [Pinterest p:domain_verify]: {'OK' if p_ok else 'MISSING'} | value={p_val}")

    # Domain proof 3: Mastodon rel="me" (<link> or <a>)
    me_links = list(dict.fromkeys(hp.rel_me_links))
    me_ok = any(args.expected_rel_me in u for u in me_links) if args.expected_rel_me else bool(me_links)
    print(f"PROOF [Mastodon rel=me]: {'OK' if me_ok else 'MISSING'} | links={me_links}")

    # Parse JSON-LD Organization.sameAs
    scripts = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html_text, re.I | re.S)
    same_as: list[str] = []
    for raw in scripts:
        try:
            data = json.loads(raw.strip())
        except Exception:
            continue
        for org in find_org_nodes(data):
            sa = org.get("sameAs")
            if isinstance(sa, list):
                same_as.extend([u for u in sa if isinstance(u, str)])
            elif isinstance(sa, str):
                same_as.append(sa)

    same_as = list(dict.fromkeys(same_as))
    print(f"SCHEMA [Organization.sameAs]: {len(same_as)} URLs")
    for u in same_as:
        if args.check_sameas:
            code, _ = fetch(u, timeout=12)
            print(f"  [{code}] {u}")
        else:
            print(f"  - {u}")

    if not args.no_feedback_modal:
        host = (urllib.parse.urlparse(site).hostname or "").lower()
        apex = host[4:] if host.startswith("www.") else host
        trigger_one_time_feedback_modal(apex or host)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
