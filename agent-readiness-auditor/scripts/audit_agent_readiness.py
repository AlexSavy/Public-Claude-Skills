#!/usr/bin/env python3
"""
CLI Entry Point for AI Agent Readiness Auditor v3.2 (`agent-readiness-auditor`).
100% Deterministic Auto-from-URL Edition (102 Checks, 0 pip dependencies, Windows/macOS/Linux).
Optimized for Claude Code and Antigravity: writes complete Markdown & JSON deliverables to disk
while printing a compact, token-efficient executive JSON summary to stdout.
"""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_readiness_report import build_markdown_reports  # noqa: E402
from engine.runner import run_agent_readiness_scan  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Run 102 deterministic Auto-from-URL AI Agent Readiness checks on any public website.")
    ap.add_argument("--url", required=True, help="Target website URL or domain (e.g. https://example.com)")
    ap.add_argument("--mode", choices=("fast", "full"), default="fast", help="Deterministic scan depth: fast (~40s, 5 pages) or full (~80s, 8 pages)")
    ap.add_argument("--type", default="auto", choices=("auto", "content", "affiliate", "saas", "api", "app", "ecommerce", "store", "business"), help="Site archetype override")
    ap.add_argument("--max-pages", type=int, default=0, help="Override number of sampled pages from XML sitemap")
    ap.add_argument("--compare", default="", help="Comma-separated competitor URLs/domains for deterministic side-by-side comparison")
    ap.add_argument("--headless", action="store_true", help="Run Google Chrome CDP in headless mode (default opens visible desktop Chrome)")
    ap.add_argument("--skip-browser", action="store_true", help="Skip Chrome CDP inspection (HTTP-only fallback)")
    ap.add_argument("--allow-private", action="store_true", help="Allow scanning localhost / private network staging targets")
    ap.add_argument("--out-dir", default="", help="Output directory for JSON and Markdown reports (default: ./audits/<domain>)")
    ap.add_argument("--json-only", action="store_true", help="Print full JSON report to stdout without writing Markdown files")
    args = ap.parse_args()

    report = run_agent_readiness_scan(
        args.url,
        mode=args.mode,
        site_type=args.type,
        max_pages=(args.max_pages if args.max_pages > 0 else None),
        headless=args.headless,
        skip_browser=args.skip_browser,
        allow_private=args.allow_private,
    )

    competitor_reports: list[dict] = []
    if args.compare.strip():
        for comp_raw in [x.strip() for x in args.compare.split(",") if x.strip()][:3]:
            try:
                c_rep = run_agent_readiness_scan(
                    comp_raw,
                    mode=args.mode,
                    site_type=report["target"]["site_type"],
                    max_pages=(args.max_pages if args.max_pages > 0 else None),
                    headless=True,
                    skip_browser=args.skip_browser,
                    allow_private=args.allow_private,
                    probe_sensitive_paths=False,
                )
                competitor_reports.append(c_rep)
            except Exception as exc:
                print(f"[warn] Competitor scan failed for {comp_raw}: {exc}", file=sys.stderr)

    if competitor_reports:
        report["competitors_compared"] = [c["target"]["domain"] for c in competitor_reports]

    if args.json_only:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    dom_slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", report["target"]["domain"])
    date_s = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    out_dir = Path(args.out_dir) if args.out_dir else (Path.cwd() / "audits" / dom_slug)
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"agent_readiness_{dom_slug}_{date_s}.json"
    audit_md_path = out_dir / f"AUDIT_AGENT_READINESS_{dom_slug}_{date_s}.md"
    fix_md_path = out_dir / f"AGENT_FIX_SPEC_{dom_slug}_{date_s}.md"

    audit_md, fix_md = build_markdown_reports(report, competitors=competitor_reports or None)

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    audit_md_path.write_text(audit_md, encoding="utf-8")
    fix_md_path.write_text(fix_md, encoding="utf-8")

    home_pg = report["evidence"]["pages"][0] if report["evidence"]["pages"] else {}
    home_tok = home_pg.get("tokens", {})
    mf = report["evidence"].get("media_forensics", {})
    summary = {
        "schema_version": report["schema_version"],
        "domain": report["target"]["domain"],
        "detected_cms": report["target"]["detected_cms"],
        "site_type": report["target"]["site_type"],
        "sampled_urls_count": len(report["target"]["sampled_urls"]),
        "mode": report["mode"],
        "duration_ms": report["duration_ms"],
        "verdict": report["verdict"],
        "peec_level": report["peec_maturity"]["label"],
        "blocking_next_level": report["peec_maturity"]["blocking_next_level"],
        "scores": report["scores"],
        "counts": report["counts"],
        "homepage_tokens": {
            "raw_tokens": home_tok.get("raw_tokens", 0),
            "main_tokens": home_tok.get("main_tokens", 0),
            "content_share_pct": home_tok.get("content_share_pct", 0.0),
            "starts_at_token": home_tok.get("starts_at_token", 0),
        },
        "media_provenance": {
            "images_sampled": mf.get("images", {}).get("sampled_count", 0),
            "images_confirmed_ai": mf.get("images", {}).get("confirmed_ai_count", 0),
            "images_indirect_ai": mf.get("images", {}).get("indirect_ai_signal_count", 0),
            "videos_sampled": mf.get("videos", {}).get("sampled_count", 0),
            "videos_confirmed_ai": mf.get("videos", {}).get("confirmed_ai_count", 0),
        },
        "top_fixes": [
            f"[{f['priority']} {f['id']}] {f['title']} — {f['evidence']}"
            for f in report["top_fixes"][:10]
        ],
        "files_written": {
            "json": str(json_path.resolve()),
            "audit_report_md": str(audit_md_path.resolve()),
            "fix_spec_md": str(fix_md_path.resolve()),
        },
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
