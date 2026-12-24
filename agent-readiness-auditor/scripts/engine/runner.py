"""
Service-Ready 100% Deterministic Auto-from-URL Scan Runner (`run_agent_readiness_scan`).
Invoked by both the Claude Code / Antigravity CLI (`audit_agent_readiness.py`) and the Web / REST / MCP server (`serve_web_api.py`).
"""

from __future__ import annotations

import datetime
import json
import random
import re
import time
import urllib.parse
from typing import Any

from . import DETERMINISTIC_CHECK_COUNT, ENGINE_NAME, SCHEMA_VERSION
from .bots import check_bot_on_paths, parse_and_lint_robots
from .cdp_agent_view import run_cdp_agent_inspection
from .http_probe import (
    check_tls_certificate,
    fetch_and_analyze_sitemap,
    fetch_url,
    probe_bot_user_agents,
    probe_canonical_redirects,
    probe_markdown_negotiation,
    run_stability_series,
    validate_public_url,
)
from .media_forensics import audit_site_media_provenance
from .protocols import probe_all_agent_protocols, probe_dns_signals, validate_link_headers, validate_llms_txt
from .safety import evaluate_site_safety
from .scorer import score_full_audit
from .tokens_aeo import analyze_page


def detect_cms_stack(headers: dict[str, str], html: str) -> str:
    h_str = " ".join(f"{k}:{v}" for k, v in headers.items()).lower()
    low = html[:40000].lower()
    if "cdn.shopify.com" in low or "x-shopid" in h_str:
        return "Shopify"
    if "/wp-content/" in low or "/wp-includes/" in low or 'content="wordpress' in low:
        return "WordPress"
    if "/_next/static/" in low or "__next_data__" in low:
        return "Next.js"
    if "/_nuxt/" in low:
        return "Nuxt"
    if "data-wf-site" in low or "webflow" in low:
        return "Webflow"
    if 'content="hugo' in low:
        return "Hugo"
    if "drupal" in low or "x-drupal" in h_str:
        return "Drupal"
    if "joomla" in low:
        return "Joomla"
    return "Custom / Static"


def infer_site_type(explicit_type: str, pages: list[dict], protos: dict) -> str:
    if explicit_type and explicit_type != "auto":
        return explicit_type
    for pg in pages:
        decl = pg.get("is_agentic_site_type", "")
        if decl in ("content", "business", "app", "store"):
            return "ecommerce" if decl == "store" else ("saas" if decl == "app" else decl)
    if any(pg["json_ld"].get("has_product_offer") for pg in pages) or protos.get("ucp", {}).get("state") == "valid":
        return "ecommerce"
    if protos.get("openapi", {}).get("state") == "valid" or protos.get("mcp", {}).get("state") == "valid":
        return "saas"
    if any(pg["links_and_forms"]["go_links_total"] > 0 for pg in pages):
        return "affiliate"
    return "content"


def build_coding_agent_fix_prompt(domain: str, scored: dict[str, Any], cms: str) -> str:
    """Generate a paste-ready prompt for Claude Code / Antigravity / Cursor to fix top findings."""
    top = scored.get("top_fixes", [])[:10]
    if not top:
        return f"All {DETERMINISTIC_CHECK_COUNT} deterministic Agent Readiness checks pass on {domain} ({scored['peec_maturity']['label']}, {scored['scores']['overall']}/100)."
    lines = [
        f"Make {domain} ({cms}) AI-agent ready (current: {scored['peec_maturity']['label']}, score {scored['scores']['overall']}/100).",
        "Fix these deterministically verified findings in priority order and re-verify each with curl / headless Chrome:",
        "",
    ]
    for idx, item in enumerate(top, 1):
        lines.append(f"{idx}. [{item['priority']} · {item['id']}] {item['title']}")
        lines.append(f"   - Evidence: {item['evidence']}")
        if item.get("fix"):
            lines.append(f"   - Required fix: {item['fix']}")
    return "\n".join(lines)


def run_agent_readiness_scan(
    url: str,
    *,
    mode: str = "fast",
    site_type: str = "auto",
    max_pages: int | None = None,
    repeats: int | None = None,
    headless: bool = False,
    skip_browser: bool = False,
    allow_private: bool = False,
    probe_sensitive_paths: bool = True,
) -> dict[str, Any]:
    """Execute the complete 100-check deterministic URL scan and return a JSON-serializable v3.0 report."""
    t_start = time.perf_counter()
    norm_url = validate_public_url(url, allow_private=allow_private)
    req_parsed = urllib.parse.urlparse(norm_url)

    init_res = fetch_url(norm_url, allow_private=allow_private)
    effective_url = init_res.final_url if init_res.status else norm_url
    parsed = urllib.parse.urlparse(effective_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    hostname = parsed.hostname or ""

    # Detect forced geo/locale path redirect away from requested path (R11)
    req_path = (req_parsed.path or "/").rstrip("/")
    eff_path = (parsed.path or "/").rstrip("/")
    forced_locale_redirect = bool(
        req_path
        and req_path != eff_path
        and any(r[1] in (301, 302, 307, 308) for r in init_res.redirects)
    )

    n_repeats = repeats if repeats is not None else (5 if mode == "full" else 4)
    n_pages = max_pages if max_pages is not None else (8 if mode == "full" else 5)

    # 1. Multi-request jitter stability on /robots.txt and homepage
    robots_url = f"{origin}/robots.txt"
    robots_stab = run_stability_series(robots_url, repeats=n_repeats, min_delay=0.4, max_delay=1.0, allow_private=allow_private)
    robots_parsed = parse_and_lint_robots(robots_stab.get("sample_body", ""), origin)
    home_stab = run_stability_series(effective_url, repeats=n_repeats, min_delay=0.4, max_delay=1.0, allow_private=allow_private)

    # 2. TLS, 4-way canonical host redirects, and 9-bot UA reachability
    tls_info = check_tls_certificate(hostname) if parsed.scheme == "https" else {"valid": False, "error": "Plain HTTP"}
    canon_redirs = probe_canonical_redirects(origin, allow_private=allow_private)
    bot_probes = probe_bot_user_agents(effective_url, init_res, allow_private=allow_private)

    # 3. Honest 404s (/nonexistent, /.well-known/nonexistent) & /index.html duplicate check
    rand_slug = f"nonexistent-agent-check-{random.randint(10000, 99999)}"
    r_404 = fetch_url(f"{origin}/{rand_slug}/", max_redirects=3, allow_private=allow_private)
    has_canon_on_404 = bool(re.search(r'<link\b[^>]*rel\s*=\s*["\']?canonical', r_404.body[:8000], re.I))
    r_wk404 = fetch_url(f"{origin}/.well-known/{rand_slug}", max_redirects=2, allow_private=allow_private)
    r_idx = fetch_url(f"{origin}/index.html", max_redirects=0, allow_private=allow_private)

    # 4. Sitemap discovery & representative URL sampling
    sm_info = fetch_and_analyze_sitemap(
        origin,
        robots_parsed.get("sitemaps", []),
        max_sample=n_pages,
        allow_private=allow_private,
        wildcard_disallows=robots_parsed.get("wildcard_disallows", []),
    )
    sampled_urls = list(sm_info.get("sampled_urls") or [effective_url])
    if effective_url not in sampled_urls:
        sampled_urls.insert(0, effective_url)
    sampled_urls = sampled_urls[:n_pages]

    # 5. Discovery & Protocol manifests
    link_hdrs = validate_link_headers(init_res, allow_private=allow_private)
    llms_info = validate_llms_txt(origin, allow_private=allow_private)
    md_neg = probe_markdown_negotiation(effective_url, allow_private=allow_private)
    protocols = probe_all_agent_protocols(origin, allow_private=allow_private)
    dns_signals = probe_dns_signals(hostname)

    # 6. Fetch & analyze each sampled page + track burst resilience (R09)
    pages_analyzed: list[dict[str, Any]] = []
    raw_pages_for_safety_and_cdp: list[tuple[str, str]] = []
    first_go_href: str | None = None
    burst_statuses: list[int | None] = []
    burst_429_without_retry = 0
    has_ratelimit_headers = bool(any(k.startswith("ratelimit") or k.startswith("x-ratelimit") for k in init_res.headers))

    for idx, purl in enumerate(sampled_urls):
        pres = init_res if (purl == effective_url and init_res.status) else fetch_url(purl, allow_private=allow_private)
        burst_statuses.append(pres.status)
        if pres.status == 429 and "retry-after" not in pres.headers:
            burst_429_without_retry += 1
        if any(k.startswith("ratelimit") or k.startswith("x-ratelimit") for k in pres.headers):
            has_ratelimit_headers = True
        p_report = analyze_page(pres, origin, check_external_links=(idx < (4 if mode == "full" else 2)), allow_private=allow_private)
        pages_analyzed.append(p_report)
        raw_pages_for_safety_and_cdp.append((pres.final_url or purl, pres.body))
        if first_go_href is None:
            m_go = re.search(r'\bhref\s*=\s*(?:"([^"]*/(?:out|redirect|track|refer|go)/[^"]+)"|\'([^\']*/(?:out|redirect|track|refer|go)/[^\']+)\'|([^\s>"\']*/(?:out|redirect|track|refer|go)/[^\s>"\']+))', pres.body, re.I)
            if m_go:
                first_go_href = urllib.parse.urljoin(pres.final_url or origin, (m_go.group(1) or m_go.group(2) or m_go.group(3)))

    # Optional tracked outbound redirect hygiene probe when redirector routes exist (G01)
    go_probe: dict[str, Any] = {"tested": False}
    if first_go_href:
        redir_prefix = "/" + urllib.parse.urlparse(first_go_href).path.strip("/").split("/")[0] + "/"
        r_go_list = fetch_url(f"{origin}{redir_prefix}", max_redirects=0, allow_private=allow_private)
        r_go_one = fetch_url(first_go_href, max_redirects=0, allow_private=allow_private)
        loc = r_go_one.headers.get("location", "")
        loops_home = loc.rstrip("/") in ("", origin.rstrip("/"))
        go_probe = {
            "tested": True,
            "prefix": redir_prefix,
            "sample_redirect_url": first_go_href,
            "status": r_go_one.status,
            "location": loc,
            "x_robots_tag": r_go_one.headers.get("x-robots-tag", ""),
            "loops_to_home": bool(r_go_one.status in (301, 302, 307, 308) and loops_home),
            "listing_200_exposed": r_go_list.status == 200 and r_go_list.is_html and len(r_go_list.body) > 400,
        }

    # Verify whether paths leaked by named robots.txt groups actually exist on origin (R05 universal calibration)
    leaked_paths_exist = False
    leaked_pats = robots_parsed.get("leaked_wildcard_patterns", [])
    if leaked_pats:
        for lpat in leaked_pats[:4]:
            if "*" in lpat or "?" in lpat:
                continue
            probe_p = lpat.rstrip("$")
            if not probe_p.startswith("/"):
                probe_p = "/" + probe_p
            rp = fetch_url(f"{origin}{probe_p}", max_redirects=0, timeout=3.5, allow_private=allow_private)
            if rp.status not in (None, 404, 410):
                leaked_paths_exist = True
                break

    cms = detect_cms_stack(init_res.headers, init_res.body)
    resolved_type = infer_site_type(site_type, pages_analyzed, protocols)

    # WordPress REST REST & user-enumeration probe (G02)
    wp_probe: dict[str, Any] = {"applicable": False}
    has_wp_link = any("/wp-json" in str(x.get("url", "")) for x in (link_hdrs.get("all_links") or []))
    if cms == "WordPress" or has_wp_link:
        r_wp_root = fetch_url(f"{origin}/wp-json/", max_redirects=1, timeout=4.5, allow_private=allow_private)
        r_wp_users = fetch_url(f"{origin}/wp-json/wp/v2/users", max_redirects=1, timeout=4.5, allow_private=allow_private)
        users_leaked = False
        if r_wp_users.status == 200 and not r_wp_users.is_html:
            try:
                u_arr = json.loads(r_wp_users.body)
                users_leaked = isinstance(u_arr, list) and len(u_arr) > 0 and isinstance(u_arr[0], dict) and "slug" in u_arr[0]
            except Exception:
                pass
        wp_probe = {
            "applicable": True,
            "wp_json_status": r_wp_root.status,
            "wp_json_valid_discovery": bool(r_wp_root.status == 200 and not r_wp_root.is_html and "namespaces" in r_wp_root.body[:4000]),
            "wp_users_status": r_wp_users.status,
            "wp_users_enumerable": users_leaked,
        }

    # SaaS / Store /pricing transparency probe (T02)
    pricing_probe: dict[str, Any] = {"applicable": False}
    if resolved_type in ("saas", "ecommerce", "store", "app"):
        r_pr = fetch_url(f"{origin}/pricing", max_redirects=2, timeout=4.5, allow_private=allow_private)
        has_home_prices = bool(re.search(r"(?:[$€£]|USD|EUR|GBP)\s?\d", init_res.body[:80000]))
        pricing_probe = {
            "applicable": True,
            "pricing_url_status": r_pr.status,
            "pricing_page_live": bool(r_pr.status == 200 and r_pr.is_html and not r_pr.is_challenge),
            "homepage_has_visible_prices": has_home_prices,
        }

    # Schema potentialAction / NLWeb search endpoint probe (M06 / P11)
    action_templates = [tpl for pg in pages_analyzed for tpl in pg["json_ld"].get("action_url_templates", [])]
    nlweb_probe: dict[str, Any] = {"action_templates": action_templates[:2], "action_tested_ok": None, "well_known_search_status": None}
    r_wks = fetch_url(f"{origin}/.well-known/search?q=test", max_redirects=1, timeout=4.0, allow_private=allow_private)
    nlweb_probe["well_known_search_status"] = r_wks.status
    nlweb_probe["well_known_search_valid"] = bool(r_wks.status == 200 and not r_wks.is_html)
    if action_templates:
        test_u = re.sub(r"\{[^}]+\}", "test", action_templates[0])
        ra = fetch_url(test_u, max_redirects=2, timeout=4.5, allow_private=allow_private)
        nlweb_probe["action_tested_ok"] = bool(ra.status is not None and ra.status < 400)

    # HTTP 402 / ACP check (T04)
    has_x402_header = any(k in init_res.headers for k in ("x-payment", "payment-required")) or init_res.status == 402

    # 7. Per-path bot crawlability check
    sampled_paths = [urllib.parse.urlparse(u).path or "/" for u in sampled_urls]
    path_bot_matrix = check_bot_on_paths(robots_stab.get("sample_body", ""), origin, sampled_paths)

    # 8. Safety scan across HTML pages + machine files
    machine_texts: list[tuple[str, str]] = [
        ("/robots.txt", robots_stab.get("sample_body", "")),
        ("/llms.txt", llms_info.get("body_excerpt", "")),
    ]
    for pkey, pval in protocols.items():
        if isinstance(pval, dict) and pval.get("body_excerpt"):
            machine_texts.append((pval.get("url", pkey), pval["body_excerpt"]))
    safety_report = evaluate_site_safety(
        origin,
        raw_pages_for_safety_and_cdp,
        machine_texts,
        allow_private=allow_private,
        probe_sensitive_paths=probe_sensitive_paths,
    )

    # 8b. Binary Image & Video Provenance, C2PA & AI-Generation Forensics (C08 / C09)
    media_report = audit_site_media_provenance(
        raw_pages_for_safety_and_cdp,
        mode=mode,
        allow_private=allow_private,
    )

    # 9. Real Google Chrome CDP Agent View (SSR vs JS, A11y tree, duplicate buttons, CLS, WebMCP, Read-Only calculator NaN check)
    if skip_browser:
        cdp_report = {"available": False, "reason": "Skipped via --skip-browser"}
    else:
        cdp_report = run_cdp_agent_inspection(
            raw_pages_for_safety_and_cdp[: (4 if mode == "full" else 2)],
            headless=headless,
            run_calculator_probe=True,
        )

    raw_evidence = {
        "non_browser_fetch_status": init_res.status,
        "forced_locale_redirect": forced_locale_redirect,
        "burst_stats": {
            "pages_fetched": len(burst_statuses),
            "statuses": burst_statuses,
            "abrupt_403_in_burst": any(s == 403 for s in burst_statuses[1:]) and init_res.status == 200,
            "http_429_without_retry_after": burst_429_without_retry,
            "has_ratelimit_headers": has_ratelimit_headers,
        },
        "robots_stability": {k: v for k, v in robots_stab.items() if k != "sample_body"},
        "robots_parsed": robots_parsed,
        "leaked_paths_exist_on_origin": leaked_paths_exist,
        "path_bot_matrix_blocked_paths": {
            p: [b for b, ok in bm.items() if not ok]
            for p, bm in path_bot_matrix.items()
            if any(not ok for ok in bm.values())
        },
        "home_stability": {k: v for k, v in home_stab.items() if k != "sample_body"},
        "tls": tls_info,
        "canonical_redirects": canon_redirs,
        "bot_ua_probes": bot_probes,
        "probe_404": {"status": r_404.status, "redirects": r_404.redirects, "has_canonical_on_404": has_canon_on_404},
        "probe_well_known_404": {"status": r_wk404.status, "is_html": r_wk404.is_html},
        "probe_index_html": {"status": r_idx.status, "location": r_idx.headers.get("location", "")},
        "sitemap": {k: v for k, v in sm_info.items() if k != "urls"},
        "link_headers": link_hdrs,
        "llms_txt": {k: v for k, v in llms_info.items() if k != "body_excerpt"},
        "markdown_negotiation": md_neg,
        "protocols": {
            k: ({kk: vv for kk, vv in v.items() if kk != "body_excerpt"} if isinstance(v, dict) else v)
            for k, v in protocols.items()
        },
        "dns_signals": dns_signals,
        "go_redirect_probe": go_probe,
        "wp_rest_probe": wp_probe,
        "pricing_probe": pricing_probe,
        "nlweb_probe": nlweb_probe,
        "has_x402_header": has_x402_header,
        "pages": pages_analyzed,
        "media_forensics": media_report,
        "safety": safety_report,
        "cdp": cdp_report,
    }

    scored = score_full_audit(raw_evidence, resolved_type)
    fix_prompt = build_coding_agent_fix_prompt(hostname, scored, cms)

    return {
        "schema_version": SCHEMA_VERSION,
        "engine": ENGINE_NAME,
        "deterministic_checks_total": DETERMINISTIC_CHECK_COUNT,
        "checked_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "duration_ms": int((time.perf_counter() - t_start) * 1000),
        "mode": mode,
        "target": {
            "input_url": url,
            "final_url": effective_url,
            "origin": origin,
            "domain": hostname,
            "detected_cms": cms,
            "site_type": resolved_type,
            "sampled_urls": sampled_urls,
        },
        **scored,
        "coding_agent_fix_prompt": fix_prompt,
        "evidence": raw_evidence,
    }
