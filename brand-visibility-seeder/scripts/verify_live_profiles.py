#!/usr/bin/env python3
"""
Verify live production website Organization.sameAs JSON-LD, domain ownership proofs
(Bluesky atproto-did, Pinterest p:domain_verify, Mastodon rel="me"), and HTTP 200 status
of every profile URL listed in sameAs.

Usage:
  python verify_live_profiles.py --site "https://example.com/"
  python verify_live_profiles.py --site "https://example.com/" --check-sameas --expected-rel-me "mastodon.social/@brand"
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request


def fetch(url: str, timeout: int = 15) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


def find_org_nodes(obj) -> list[dict]:
    found = []
    if isinstance(obj, dict):
        t = obj.get("@type")
        if t == "Organization" or (isinstance(t, list) and "Organization" in t):
            found.append(obj)
        for v in obj.values():
            found.extend(find_org_nodes(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(find_org_nodes(item))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify production Organization.sameAs and domain proofs.")
    parser.add_argument("--site", required=True, help="Production site homepage URL (e.g. https://example.com/)")
    parser.add_argument("--expected-rel-me", default="", help="Expected Mastodon rel='me' substring")
    parser.add_argument("--expected-pinterest", default="", help="Expected Pinterest p:domain_verify token")
    parser.add_argument("--check-sameas", action="store_true", help="Also HTTP-probe each URL inside Organization.sameAs")
    args = parser.parse_args()

    site = args.site.rstrip("/") + "/"
    status, html = fetch(site)
    print(f"SITE: {site} -> HTTP {status}")
    if status != 200:
        return 1

    # Domain proof 1: Bluesky /.well-known/atproto-did
    did_status, did_body = fetch(site + ".well-known/atproto-did")
    print(f"PROOF [Bluesky atproto-did]: HTTP {did_status} | {did_body.strip()[:60]}")

    # Domain proof 2: Pinterest meta tag
    p_match = re.search(r'p:domain_verify["\']?\s+content=["\']?([a-f0-9]+)', html, re.I)
    p_val = p_match.group(1) if p_match else None
    p_ok = (p_val == args.expected_pinterest) if args.expected_pinterest else bool(p_val)
    print(f"PROOF [Pinterest p:domain_verify]: {'OK' if p_ok else 'MISSING'} | value={p_val}")

    # Domain proof 3: Mastodon rel="me"
    me_links = re.findall(r'<link[^>]+rel=["\']?me["\']?[^>]+href=["\']?([^"\'\s>]+)', html, re.I)
    me_ok = any(args.expected_rel_me in u for u in me_links) if args.expected_rel_me else bool(me_links)
    print(f"PROOF [Mastodon rel=me]: {'OK' if me_ok else 'MISSING'} | links={me_links}")

    # Parse JSON-LD Organization.sameAs
    scripts = re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.I | re.S)
    same_as: list[str] = []
    for raw in scripts:
        try:
            data = json.loads(raw)
        except Exception:
            continue
        for org in find_org_nodes(data):
            sa = org.get("sameAs")
            if isinstance(sa, list):
                same_as.extend([u for u in sa if isinstance(u, str)])
            elif isinstance(sa, str):
                same_as.append(sa)

    print(f"SCHEMA [Organization.sameAs]: {len(same_as)} URLs")
    for u in same_as:
        if args.check_sameas:
            code, _ = fetch(u, timeout=12)
            print(f"  [{code}] {u}")
        else:
            print(f"  - {u}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
