#!/usr/bin/env python3
"""
Portable Telegra.ph 100%-API publisher (Wave 1, zero CAPTCHA).
Creates a brand author account and publishes structured HTML/Markdown-like JSON articles.

Usage:
  python publish_telegraph.py --short-name "BrandDesk" --author "Brand Research" --author-url "https://example.com/" --input articles.json --out telegraph_live.json

Input JSON format (list of articles):
[
  {
    "title": "Article Title",
    "nodes": [
      {"tag": "p", "children": ["Intro paragraph with ", {"tag": "a", "attrs": {"href": "https://example.com/"}, "children": ["canonical link"]}, "."]},
      {"tag": "h3", "children": ["Section Heading"]},
      {"tag": "ul", "children": [{"tag": "li", "children": ["Bullet 1"]}]}
    ]
  }
]
"""

import argparse
import json
import urllib.parse
import urllib.request


def api_call(method: str, params: dict) -> dict:
    url = f"https://api.telegra.ph/{method}"
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.loads(r.read().decode("utf-8"))
    if not res.get("ok"):
        raise RuntimeError(f"Telegra.ph {method} failed: {res}")
    return res["result"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a Telegra.ph account and publish articles via API.")
    parser.add_argument("--short-name", required=True, help="Account short name (1-32 chars)")
    parser.add_argument("--author", required=True, help="Public author name")
    parser.add_argument("--author-url", required=True, help="Canonical website URL")
    parser.add_argument("--input", required=True, help="Path to JSON array of articles ({title, nodes})")
    parser.add_argument("--out", default="telegraph_live.json", help="Output JSON artifact path (keep gitignored!)")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        articles = json.load(f)

    account = api_call(
        "createAccount",
        {
            "short_name": args.short_name,
            "author_name": args.author,
            "author_url": args.author_url,
        },
    )
    token = account["access_token"]
    published = []

    for art in articles:
        page = api_call(
            "createPage",
            {
                "access_token": token,
                "title": art["title"],
                "author_name": args.author,
                "author_url": args.author_url,
                "content": json.dumps(art["nodes"], ensure_ascii=False),
                "return_content": "false",
            },
        )
        published.append({"title": page["title"], "url": page["url"], "path": page["path"]})
        print("PUBLISHED:", page["url"])

    result = {
        "short_name": account.get("short_name"),
        "author_name": account.get("author_name"),
        "author_url": account.get("author_url"),
        "access_token": token,
        "auth_url": account.get("auth_url"),
        "pages": published,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"Saved token & {len(published)} live URLs to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
