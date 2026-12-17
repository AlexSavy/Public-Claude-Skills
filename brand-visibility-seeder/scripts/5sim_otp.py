#!/usr/bin/env python3
"""
Portable 5sim.net SMS/OTP CLI helper (pure Python stdlib — zero dependencies).
Works identically in Claude Code and Antigravity on Windows, macOS, and Linux.

Reads FIVESIM_API_KEY from --env <path> (default: .env.5sim) or FIVESIM_API_KEY env var.
Never hardcode API keys in this file or commit .env.5sim to git.

Routing rule:
  - ALWAYS use dedicated service product slugs for major socials/platforms
    (e.g. linkedin, instagram, twitter, facebook, tiktok, google, telegram,
    discord, reddit, beehiiv, trustpilot, github).
  - Use generic 'other' ONLY for secondary/unlisted sites that have no dedicated product.

Usage:
  python 5sim_otp.py profile [--env .env.5sim]
  python 5sim_otp.py prices <product> [--country <name>] [--top 10]
  python 5sim_otp.py buy <country> <operator> <product>
  python 5sim_otp.py check <order_id> [--wait 90] [--poll 5]
  python 5sim_otp.py finish <order_id>
  python 5sim_otp.py cancel <order_id>
  python 5sim_otp.py ban <order_id>
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://5sim.net/v1"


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


def get_api_key(env_path: str) -> str:
    file_env = load_env_file(env_path)
    key = os.environ.get("FIVESIM_API_KEY") or file_env.get("FIVESIM_API_KEY") or ""
    if not key or "REPLACE_WITH" in key:
        print(
            "ERROR: Missing FIVESIM_API_KEY. Set it in .env.5sim (copy from templates/env.5sim.example) "
            "or as an environment variable.",
            file=sys.stderr,
        )
        raise SystemExit(2)
    return key


def request_json(path: str, api_key: str | None = None) -> dict:
    headers = {"Accept": "application/json", "User-Agent": "brand-visibility-seeder/1.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(f"{BASE_URL}{path}", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", "ignore").strip()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        print(f"HTTP {e.code} on {path}: {body}", file=sys.stderr)
        raise SystemExit(1)


def cmd_profile(args: argparse.Namespace) -> int:
    key = get_api_key(args.env)
    data = request_json("/user/profile", key)
    print(json.dumps({
        "balance": data.get("balance"),
        "frozen_balance": data.get("frozen_balance"),
        "rating": data.get("rating"),
        "default_country": data.get("default_country", {}).get("name"),
    }, indent=2))
    return 0


def cmd_prices(args: argparse.Namespace) -> int:
    q = {"product": args.product}
    if args.country:
        q["country"] = args.country
    data = request_json(f"/guest/prices?{urllib.parse.urlencode(q)}")
    rows = []
    for country, products in data.items():
        if not isinstance(products, dict):
            continue
        ops = products.get(args.product, {})
        if not isinstance(ops, dict):
            continue
        for op, info in ops.items():
            if not isinstance(info, dict):
                continue
            count = int(info.get("count") or 0)
            if count <= 0:
                continue
            rows.append({
                "country": country,
                "operator": op,
                "cost": float(info.get("cost") or 0),
                "count": count,
                "rate": float(info.get("rate") or 0),
            })
    rows.sort(key=lambda r: (-r["rate"], r["cost"]))
    if not rows:
        print(f"No stock currently available for product='{args.product}'.")
        return 0
    print(f"{'COUNTRY':<16} {'OPERATOR':<14} {'COST':>8} {'STOCK':>8} {'RATE%':>8}")
    for r in rows[: args.top]:
        print(f"{r['country']:<16} {r['operator']:<14} {r['cost']:>8.2f} {r['count']:>8d} {r['rate']:>7.1f}%")
    return 0


def cmd_buy(args: argparse.Namespace) -> int:
    key = get_api_key(args.env)
    path = f"/user/buy/activation/{urllib.parse.quote(args.country)}/{urllib.parse.quote(args.operator)}/{urllib.parse.quote(args.product)}"
    data = request_json(path, key)
    print(json.dumps({
        "id": data.get("id"),
        "phone": data.get("phone"),
        "country": data.get("country"),
        "operator": data.get("operator"),
        "product": data.get("product"),
        "price": data.get("price"),
        "status": data.get("status"),
        "expires": data.get("expires"),
    }, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    key = get_api_key(args.env)
    deadline = time.time() + max(0, args.wait)
    while True:
        data = request_json(f"/user/check/{args.order_id}", key)
        sms_list = data.get("sms") or []
        status = data.get("status")
        if sms_list or time.time() >= deadline or status in ("FINISHED", "CANCELED", "BANNED", "TIMEOUT"):
            print(json.dumps({
                "id": data.get("id"),
                "phone": data.get("phone"),
                "status": status,
                "sms": [
                    {"code": s.get("code"), "text": s.get("text"), "sender": s.get("sender")}
                    for s in sms_list
                ],
            }, indent=2, ensure_ascii=False))
            return 0
        time.sleep(max(2, args.poll))


def cmd_order_action(args: argparse.Namespace, action: str) -> int:
    key = get_api_key(args.env)
    data = request_json(f"/user/{action}/{args.order_id}", key)
    print(json.dumps({"id": data.get("id"), "status": data.get("status"), "action": action}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Portable 5sim.net SMS/OTP CLI helper.")
    parser.add_argument("--env", default=".env.5sim", help="Path to .env.5sim file (default: ./.env.5sim)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("profile", help="Show account balance and status")

    p_prices = sub.add_parser("prices", help="List available countries, operators, prices, and delivery rates")
    p_prices.add_argument("product", help="Dedicated 5sim product slug (e.g. linkedin, instagram, twitter, beehiiv, trustpilot; use 'other' only for secondary unlisted sites)")
    p_prices.add_argument("--country", default="", help="Optional country filter (e.g. canada, poland)")
    p_prices.add_argument("--top", type=int, default=12, help="Number of results to show")

    p_buy = sub.add_parser("buy", help="Purchase an activation number")
    p_buy.add_argument("country")
    p_buy.add_argument("operator")
    p_buy.add_argument("product")

    p_check = sub.add_parser("check", help="Check or poll for incoming SMS")
    p_check.add_argument("order_id", type=int)
    p_check.add_argument("--wait", type=int, default=0, help="Seconds to poll until SMS arrives (default: 0 = single check)")
    p_check.add_argument("--poll", type=int, default=5, help="Poll interval seconds (default: 5)")

    for act in ("finish", "cancel", "ban"):
        p_act = sub.add_parser(act, help=f"{act.title()} an order by ID")
        p_act.add_argument("order_id", type=int)

    args = parser.parse_args()
    if args.cmd == "profile":
        return cmd_profile(args)
    if args.cmd == "prices":
        return cmd_prices(args)
    if args.cmd == "buy":
        return cmd_buy(args)
    if args.cmd == "check":
        return cmd_check(args)
    return cmd_order_action(args, args.cmd)


if __name__ == "__main__":
    raise SystemExit(main())
