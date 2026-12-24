"""
Markdown Report & Developer Fix-Spec Builder for agent-readiness-auditor (v3.2 — 102 Deterministic URL Checks).
Produces:
  1. AUDIT_AGENT_READINESS_<domain>_<date>.md — Owner + SEO + Engineering diagnostic report
  2. AGENT_FIX_SPEC_<domain>_<date>.md — Prioritized P0 -> P1 -> P2 / Exp engineering tickets + paste-ready Coding-Agent Prompt
"""

from __future__ import annotations

from typing import Any


CMS_HINTS: dict[str, dict[str, str]] = {
    "WordPress": {
        "R05": "Delete redundant named 'Allow: /' groups in robots.txt (since User-agent: * already allows '/') or repeat Disallow rules inside every named User-agent group.",
        "F07": "In Nginx/Apache (.htaccess), add a `^/\\.well-known/` pass-through before the `index.php` front-controller catch-all so missing `/.well-known/*` files return HTTP 404.",
        "F15": "Either remove the locked REST Link header (`remove_action('template_redirect', 'rest_output_link_header', 11);`) or allow public HTTP 200 discovery on `/wp-json/` root.",
        "G02": "Restrict `/wp-json/wp/v2/users` with `401/403` so WordPress author login slugs cannot be enumerated publicly.",
        "D07": "Yoast/Rank Math emit `max-snippet:-1, max-image-preview:large` automatically when indexing is enabled; remove custom `nosnippet` overrides.",
    },
    "Next.js": {
        "D01": "Move primary data fetching from client `useEffect` into async React Server Components (`app/page.tsx`) so initial HTML holds >=80% of copy.",
        "D02": "Server-render pricing tables, comparison matrices, and default calculator outputs in initial HTML rather than client-only `fetch()`.",
        "F07": "Exclude `/.well-known/:path*` from catch-all `middleware.ts` and dynamic `[[...slug]]` routes so unimplemented manifests return `notFound()` (HTTP 404).",
        "F13": "Add `app/llms.txt/route.ts` returning `new Response(markdown, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } })`.",
    },
    "Shopify": {
        "R03": "Edit `templates/robots.txt.liquid` to keep `OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, and `PerplexityBot` allowed on catalog pages.",
        "T01": "Render selected variant price, currency, and stock directly in Liquid alongside complete `Product` + `Offer` JSON-LD.",
    },
    "Hugo": {
        "M01": "Build the Schema `@graph` in one Hugo `dict`/`slice` and serialize once (`{{ $graph | jsonify | safeJS }}`) — never run `jsonify` twice.",
        "F13": "Add a custom `LLMS` output format in `hugo.toml` (`mediaType = 'text/plain'`, `baseName = 'llms'`) generated from `site.Data` so links never drift.",
        "G01": "Ensure internal redirect routes return HTTP 302 with `X-Robots-Tag: noindex`, omit index listings, and repeat `Disallow` rules across named bot groups.",
    },
}


STATUS_BADGE = {
    "PASS": "PASS",
    "EXP_PASS": "PASS (Exp)",
    "WARN": "WARN",
    "EXP_WARN": "WARN (Exp)",
    "FAIL": "FAIL",
    "EXP_FAIL": "FAIL (Exp)",
    "BLOCKED": "BLOCKED",
    "RESTRICTED": "RESTRICTED",
    "EXP_INFO": "INFO (Optional)",
    "NA": "N/A",
}


def build_markdown_reports(
    report: dict[str, Any],
    *,
    competitors: list[dict[str, Any]] | None = None,
) -> tuple[str, str]:
    """Return (audit_report_md, fix_spec_md)."""
    tgt = report["target"]
    dom = tgt["domain"]
    cms = tgt["detected_cms"]
    stype = tgt["site_type"]
    sc = report["scores"]
    pm = report["peec_maturity"]
    cnt = report["counts"]
    ev = report["evidence"]
    date_s = report["checked_at"][:10]

    a_lines: list[str] = [
        f"# AI Agent Readiness Audit Report (v3.2 Deterministic URL Edition) — `{dom}`",
        "",
        f"- **Checked At:** `{report['checked_at']}` · **Mode:** `{report['mode']}` (`{report['duration_ms']} ms`) · **Checks Evaluated:** `{cnt['total_checks']}` (`100%` Auto-from-URL)",
        f"- **Target URL:** {tgt['final_url']} · **Detected Stack:** `{cms}` · **Archetype:** `{stype}`",
        f"- **Overall Verdict:** **{report['verdict']}**",
        f"- **Peec 5-Level Maturity:** **{pm['label']}** (`Level {pm['level']} / {pm['max_applicable_level']}`)",
        f"- **Engineering Readiness Score:** **`{sc['overall']} / 100`** (Safety Gate: `{sc['safety_gate']}`)",
        "",
        "## 1. Dual-Layer Executive Scorecard",
        "",
        "| Dimension | Score | Weight | Scope (102 Deterministic URL Checks) |",
        "| :--- | :---: | :---: | :--- |",
        f"| **Access & Discovery** (`R01–R18`, `F01–F17`) | **`{sc['access_and_discovery']}/100`** | 35% | `robots.txt` RFC 9309, 58 AI bots, WAF jitter stability, XML sitemap, honest 404s, `llms.txt`, `Link:` |",
        f"| **Readability & Token Efficiency** (`D01–D11`, `M01–M15`) | **`{sc['readability_and_tokens']}/100`** | 30% | SSR vs JS parity, 5-bucket Token Cost, `Vary: Accept` Markdown, 5-layer JSON-LD & live `sameAs` |",
        f"| **Actionability & Browser A11y Tree** (`A01–A08`, `P01–P12`, `T01–T04`) | **`{sc['actionability_and_a11y']}/100`** | 20% | Chrome CDP Accessibility Tree, duplicate CTAs, CLS, forms, `NaN` safety, WebMCP/MCP/OAuth/UCP |",
        f"| **Citability & Authenticity** (`C01–C09`, `G01–G03`) | **`{sc['citability_and_aeo']}/100`** | 15% | Ski-Ramp `<table>`, entity density, Fan-Out H2s, Full-Page Zipf, Anti-AI, binary Image/Video C2PA forensics |",
        f"| **Safety Hard Penalty Gate** (`S01–S05`) | **`{sc['safety_gate']}`** | Penalty (`-{sc['safety_penalty_applied']}`) | 8-surface Prompt Injection, `U+E0000` Unicode Tag smuggling, secret/path leaks, anti-phishing |",
        "",
        f"**Counts:** `{cnt['p0_fail']}` P0 Critical · `{cnt['p1_fail']}` P1 High · `{cnt['warnings']}` Warnings · `{cnt['passed']}` Passed · `{cnt['info_or_na']}` Optional/N/A",
        "",
    ]

    if pm["blocking_next_level"]:
        a_lines.extend([
            f"### Checks Currently Blocking Level {pm['level'] + 1}",
            *[f"- **{b}**" for b in pm["blocking_next_level"]],
            "",
        ])

    a_lines.extend([
        "## 2. Token Cost & Signal-to-Noise Breakdown (Sampled Pages)",
        "",
        "| Page | Raw HTML Tokens | Main Copy Tokens | Content Share % | Content Starts At | Est. Markdown Saving | Words (SSR) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for pg in ev["pages"]:
        tk = pg["tokens"]
        path_lbl = pg["url"].replace(tgt["origin"], "") or "/"
        a_lines.append(
            f"| `{path_lbl}` | `{tk['raw_tokens']:,}` | `{tk['main_tokens']:,}` | **`{tk['content_share_pct']}%`** | "
            f"token `{tk['starts_at_token']:,}` | `-{tk['markdown_saving_pct']}%` (`~{tk['estimated_markdown_tokens']:,}` tok) | `{pg['content_delivery']['word_count']:,}` |"
        )
    a_lines.append("")

    a_lines.extend([
        "## 3. Live AI Crawler & User-Agent WAF Probe",
        "",
        "| Bot User-Agent | Class | HTTP Status | TTFB | Response Bytes | vs Browser | WAF Challenge | Content Parity |",
        "| :--- | :--- | :---: | ---: | ---: | :---: | :---: | :---: |",
    ])
    for tok, binfo in ev["bot_ua_probes"]["bots"].items():
        a_lines.append(
            f"| `{tok}` | `{binfo['class']}` | `{binfo['status']}` | `{binfo['ttfb_ms']}ms` | `{binfo['bytes']:,}B` | "
            f"`{int(binfo['size_ratio_vs_browser']*100)}%` | `{'YES' if binfo['is_challenge'] else 'No'}` | `{'OK' if binfo['parity_ok'] else 'DIFF'}` |"
        )
    a_lines.append("")

    cdp = ev["cdp"]
    a_lines.append("## 4. Browser-Agent View (Real Google Chrome CDP & Accessibility Tree)")
    a_lines.append("")
    if cdp.get("available") and cdp.get("pages"):
        a_lines.append("| Page | SSR Word Overlap | Nav SSR Overlap | Controls (Named / Unnamed / Weak) | Ambiguous Duplicates | Fake `div` Clicks | CLS | Console / Net Errors |")
        a_lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for cp in cdp["pages"]:
            p_lbl = cp["url"].replace(tgt["origin"], "") or "/"
            svj = cp["ssr_vs_js"]
            ctrl = cp["desktop_1440"].get("controls", {})
            tot_c = ctrl.get("total", 0)
            unn_c = ctrl.get("unnamed", 0)
            wk_c = ctrl.get("weakNames", 0)
            dups_c = len(ctrl.get("duplicateAmbiguous", []))
            fakes_c = len(ctrl.get("fakeClickTargets", []))
            cls_v = cp["desktop_1440"].get("cls", 0)
            errs_c = f"{len(cp['console_errors'])} JS / {len(cp['network_errors'])} Net"
            a_lines.append(
                f"| `{p_lbl}` | `{int(svj['ssr_word_ratio']*100)}%` | `{int(svj['nav_ssr_overlap_ratio']*100)}%` | "
                f"`{tot_c - unn_c}` / `{unn_c}` / `{wk_c}` | `{dups_c}` | `{fakes_c}` | `{cls_v}` | `{errs_c}` |"
            )
        a_lines.append("")
    else:
        a_lines.append(f"> Chrome CDP inspection skipped: `{cdp.get('reason', 'n/a')}`\n")

    mf = ev.get("media_forensics", {})
    img_mf = mf.get("images", {})
    vid_mf = mf.get("videos", {})
    a_lines.append("## 5. Media Provenance & AI-Generation Forensics (Binary Images & Video)")
    a_lines.append("")
    a_lines.append(
        f"- **Images Sampled:** `{img_mf.get('sampled_count', 0)}` (of `{img_mf.get('discovered_total', 0)}` discovered) · "
        f"**Confirmed AI Binary Metadata:** `{img_mf.get('confirmed_ai_count', 0)}` · "
        f"**Indirect AI Signals:** `{img_mf.get('indirect_ai_signal_count', 0)}` · "
        f"**Neutral `NO_META` (CDN-stripped):** `{img_mf.get('no_meta_neutral_count', 0)}` · "
        f"**EXIF GPS Leaks:** `{img_mf.get('gps_leak_count', 0)}` · "
        f"**Primitive LLM `<svg>`:** `{img_mf.get('primitive_llm_svg_count', 0)}`"
    )
    a_lines.append(
        f"- **Videos Sampled (256 KB HTTP Range):** `{vid_mf.get('sampled_count', 0)}` · "
        f"**Confirmed AI Video Containers:** `{vid_mf.get('confirmed_ai_count', 0)}` · "
        f"**Synthetic Avatar Embeds:** `{len(vid_mf.get('synthetic_avatar_embeds', []))}` · "
        f"**Indirect Synthetic Signals:** `{vid_mf.get('indirect_ai_signal_count', 0)}`"
    )
    a_lines.append("")
    media_items = [( "Image", x) for x in img_mf.get("items", [])[:10]] + [("Video", x) for x in vid_mf.get("items", [])[:4]]
    if media_items:
        a_lines.append("| Kind | Asset | Format & Dimensions / Duration | Provenance State | C2PA | Confirmed AI / Indirect Signals |")
        a_lines.append("| :---: | :--- | :---: | :---: | :---: | :--- |")
        for kind, it in media_items:
            u_short = str(it.get("url", "")).replace(tgt["origin"], "")[:68] or "/"
            if kind == "Image":
                spec = f"`{it.get('format', '?')}` `{it.get('width', 0)}x{it.get('height', 0)}`"
            else:
                dur_s = f" `{it['duration_s']}s`" if it.get("duration_s") is not None else ""
                aud_s = f" audio=`{it['has_audio_track']}`" if it.get("has_audio_track") is not None else ""
                spec = f"`{it.get('format', '?')}`{dur_s}{aud_s}"
            c2pa_lbl = "AI" if it.get("c2pa_ai_digital_source") else ("Yes" if it.get("has_c2pa") else "No")
            notes = list(it.get("confirmed_ai_markers", [])) + list(it.get("indirect_signals", []))
            if it.get("has_gps_leak"):
                notes.append("EXIF_GPS_LEAK")
            if it.get("broken_exif_ascii"):
                notes.append("BROKEN_EXIF_ASCII")
            a_lines.append(f"| `{kind}` | `{u_short}` | {spec} | `{it.get('provenance_state', '?')}` | `{c2pa_lbl}` | {', '.join(notes) if notes else 'Clean'} |")
        a_lines.append("")

    if competitors:
        a_lines.extend([
            "## 6. Competitor Readiness Benchmark (Like-for-Like Depth, Passive Safety Scan on Competitors)",
            "",
            "| Domain | Pages Sampled | Peec Level | Overall | Access | Readability | Actionability | Citability | Safety |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
            f"| **`{dom}` (Target)** | `{len(tgt['sampled_urls'])}` | **{pm['label']}** | **`{sc['overall']}`** | `{sc['access_and_discovery']}` | `{sc['readability_and_tokens']}` | `{sc['actionability_and_a11y']}` | `{sc['citability_and_aeo']}` | `{sc['safety_gate']}` |",
        ])
        target_pass_ids = {c["id"] for c in report["checks"] if c["status"] in ("PASS", "EXP_PASS")}
        only_comp_passes: list[str] = []
        for comp in competitors:
            cd = comp["target"]["domain"]
            csc = comp["scores"]
            cpages = len(comp["target"]["sampled_urls"])
            a_lines.append(
                f"| `{cd}` | `{cpages}` | {comp['peec_maturity']['label']} | `{csc['overall']}` | `{csc['access_and_discovery']}` | `{csc['readability_and_tokens']}` | `{csc['actionability_and_a11y']}` | `{csc['citability_and_aeo']}` | `{csc['safety_gate']}` |"
            )
            for cc in comp["checks"]:
                if cc["status"] in ("PASS", "EXP_PASS") and cc["id"] not in target_pass_ids:
                    tag = f"`{cc['id']}` ({cc['title']}) — passed by `{cd}`"
                    if tag not in only_comp_passes:
                        only_comp_passes.append(tag)
        a_lines.append("")
        if only_comp_passes:
            a_lines.append("### Checks Passed by Competitors That Target Currently Misses")
            a_lines.extend([f"- {x}" for x in only_comp_passes[:12]])
            a_lines.append("")

    a_lines.extend([
        "## 7. Complete 102-Check Diagnostic Ledger",
        "",
        "| ID | Priority | Check | Verdict | Measured Evidence | Why It Matters |",
        "| :--- | :---: | :--- | :---: | :--- | :--- |",
    ])
    for c in report["checks"]:
        gate_tag = " **G**" if c["is_gate"] else ""
        ev_short = str(c["evidence"]).replace("|", "\\|")[:165]
        why_short = str(c["why"]).replace("|", "\\|")[:150]
        a_lines.append(f"| `{c['id']}` | `{c['priority']}`{gate_tag} | **{c['title']}** | `{STATUS_BADGE.get(c['status'], c['status'])}` | {ev_short} | {why_short} |")
    a_lines.append("")

    cms_map = CMS_HINTS.get(cms, {})
    actionable = [c for c in report["checks"] if c["status"] in ("FAIL", "BLOCKED", "WARN", "EXP_FAIL", "EXP_WARN")]
    prio_order = {"P0": 0, "P1": 1, "P2": 2, "Exp": 3}
    actionable.sort(key=lambda x: (prio_order.get(x["priority"], 9), -x["weight"]))

    f_lines: list[str] = [
        f"# Engineering Fix Specification — AI Agent Readiness (`{dom}`)",
        "",
        f"- **Date:** `{date_s}` · **Detected Stack:** `{cms}` · **Current Level:** **{pm['label']}** (`{sc['overall']}/100`)",
        f"- **Actionable Tickets:** `{len(actionable)}` prioritized items (`P0` -> `P1` -> `P2` / broken `Exp`)",
        "",
        "## 1. Ready-to-Paste Prompt for Coding Agent (Claude Code / Antigravity / Cursor)",
        "",
        "```text",
        report["coding_agent_fix_prompt"],
        "```",
        "",
        "## 2. Prioritized Engineering Tickets",
        "",
    ]

    if not actionable:
        f_lines.append("All 102 deterministic Agent Readiness checks passed with 0 actionable defects.")
    else:
        for idx, c in enumerate(actionable, 1):
            cms_tip = cms_map.get(c["id"], "")
            f_lines.extend([
                f"### Ticket #{idx:02d} — `[{c['priority']}{' · GATE' if c['is_gate'] else ''}]` `{c['id']}`: {c['title']}",
                f"- **Status:** `{c['status']}` · **Section:** {c['section']} · **Weight:** `{c['weight']}` · **Reference:** `{c['source']}`",
                f"- **Measured Evidence:** `{c['evidence']}`",
                f"- **Why It Matters:** {c['why']}",
                f"- **Required Fix:** {c['fix'] or 'Resolve the reported discrepancy and re-verify via audit_agent_readiness.py.'}",
            ])
            if cms_tip:
                f_lines.append(f"- **{cms} Implementation Hint:** {cms_tip}")
            f_lines.extend([
                f"- **Definition of Done:** Re-running `audit_agent_readiness.py --url {tgt['origin']}` reports `PASS` on `{c['id']}`.",
                "",
            ])

    return "\n".join(a_lines), "\n".join(f_lines)
