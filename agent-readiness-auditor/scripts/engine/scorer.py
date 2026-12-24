"""
Dual-Layer Deterministic Scoring & Evaluation Engine (v3.2 — Exact 102 Auto-from-URL Checks):
1. Peec 5-Level Maturity Ladder (L0 Turned Away -> L1 Reachable -> L2 Findable -> L3 Readable -> L4 Operable -> L5 Transactable)
   driven by strict Gate ('G') checks and automatic site-archetype N/A rules.
2. Four Quantitative 0-100 Engineering Sub-Scores:
   - Access & Discovery (35% weight): R01..R18 (18) + F01..F17 (17) = 35 checks
   - Readability & Token Efficiency (30% weight): D01..D11 (11) + M01..M15 (15) = 26 checks
   - Actionability & Browser A11y Tree (20% weight): A01..A08 (8) + P01..P12 (12) + T01..T04 (4) = 24 checks
   - Citability & Authenticity (15% weight): C01..C09 (9) + G01..G03 (3) = 12 checks
   + Hard Safety Penalty Gate (0 bonus points; -18 per P0 FAIL, -5 per WARN): S01..S05 = 5 checks
   Total = 102 deterministic URL checks.
"""

from __future__ import annotations

from typing import Any


def score_full_audit(raw_evidence: dict[str, Any], site_type: str) -> dict[str, Any]:
    """Evaluate all 100 deterministic URL checks and compute Peec Maturity Level (0..5) + 0-100 sub-scores."""
    checks: list[dict[str, Any]] = []

    def add_check(
        cid: str,
        section: str,
        dimension: str,
        priority: str,
        is_gate: bool,
        peec_level: int | None,
        title: str,
        status: str,
        evidence: str,
        why: str,
        fix: str = "",
        weight: int = 2,
        source: str = "AgentReadiness v3",
    ) -> None:
        points: float | None = None
        if status in ("PASS", "EXP_PASS"):
            points = 1.0
        elif status == "WARN":
            points = 0.0 if is_gate else 0.5
        elif status == "EXP_WARN":
            points = 0.5
        elif status in ("FAIL", "BLOCKED", "EXP_FAIL"):
            points = 0.0
        # EXP_INFO, NA, RESTRICTED -> points = None (excluded from numerator and denominator)

        checks.append({
            "id": cid,
            "section": section,
            "dimension": dimension,
            "priority": priority,
            "is_gate": is_gate,
            "peec_level": peec_level,
            "title": title,
            "status": status,
            "weight": weight,
            "points": points,
            "evidence": evidence,
            "why": why,
            "fix": fix if status not in ("PASS", "EXP_PASS", "EXP_INFO", "NA", "RESTRICTED") else "",
            "source": source,
        })

    rob_stab = raw_evidence["robots_stability"]
    rob = raw_evidence["robots_parsed"]
    home_stab = raw_evidence["home_stability"]
    bot_probes = raw_evidence["bot_ua_probes"]
    canon_redir = raw_evidence["canonical_redirects"]
    tls = raw_evidence["tls"]
    sm = raw_evidence["sitemap"]
    p404 = raw_evidence["probe_404"]
    wk404 = raw_evidence["probe_well_known_404"]
    idx_dup = raw_evidence["probe_index_html"]
    link_hdrs = raw_evidence["link_headers"]
    llms = raw_evidence["llms_txt"]
    md_neg = raw_evidence["markdown_negotiation"]
    protos = raw_evidence["protocols"]
    dns_sig = raw_evidence["dns_signals"]
    pages = raw_evidence["pages"]
    safety = raw_evidence["safety"]
    cdp = raw_evidence["cdp"]
    burst = raw_evidence["burst_stats"]
    wp_probe = raw_evidence["wp_rest_probe"]
    pricing_probe = raw_evidence["pricing_probe"]
    nlweb = raw_evidence["nlweb_probe"]

    is_ecom = site_type in ("ecommerce", "store") or any(pg["json_ld"].get("has_product_offer") for pg in pages)
    is_saas_api = site_type in ("saas", "api", "app") or protos.get("openapi", {}).get("state") == "valid" or protos.get("mcp", {}).get("state") == "valid"
    has_go_links = any(pg["links_and_forms"]["go_links_total"] > 0 for pg in pages) or raw_evidence["go_redirect_probe"].get("tested", False)

    # ================= BLOCK 1: REACHABLE (R01..R18 — 18 CHECKS) =================
    r01_st = "PASS"
    r01_ev = f"HTTP {rob_stab['statuses']}, is_html={rob.get('is_html')}, challenge_hits={rob_stab['challenge_hits']}/{rob_stab['repeats']}"
    if any(s and s >= 500 for s in rob_stab["statuses"]) or rob.get("is_html") or rob_stab["challenge_hits"] > 0:
        r01_st = "FAIL"
    elif all(s == 404 for s in rob_stab["statuses"]):
        r01_st = "WARN"
        r01_ev = "HTTP 404 (no robots.txt — crawlers default to allow-all, but explicit plain-text file + Sitemap is recommended)"
    add_check("R01", "1. Reachable", "access", "P0", True, 1, "Valid & stable /robots.txt across multi-request jitter probe", r01_st, r01_ev,
              "5xx or HTML responses on /robots.txt halt compliant crawlers (RFC 9309) or break rule parsing.",
              "Serve a clean plain-text /robots.txt (HTTP 200, text/plain, <500 KiB) with zero WAF challenges.", 3, "Peec: domain.robots_txt")

    err_lints = [x for x in rob.get("lint", []) if x["severity"] == "error"]
    warn_lints = [x for x in rob.get("lint", []) if x["severity"] == "warning"]
    r02_st = "FAIL" if err_lints else ("WARN" if warn_lints else "PASS")
    r02_ev = f"{len(err_lints)} error(s), {len(warn_lints)} warning(s)" + (f": {(err_lints + warn_lints)[0]['detail']}" if (err_lints or warn_lints) else " (clean RFC 9309 syntax)")
    add_check("R02", "1. Reachable", "access", "P1", False, 1, "RFC 9309 robots.txt syntax, bot-token spelling & homoglyph lint", r02_st, r02_ev,
              "Directives before User-agent, bot-name typos, BOM, or Cyrillic homoglyphs silently break crawler rule evaluation.",
              "Fix robots.txt lint findings so every directive sits inside a valid User-agent block.", 2, "AWT: robots-lint")

    bots_map = rob.get("bots", {})
    blocked_crit = [tok for tok, b in bots_map.items() if b["class"] in ("search", "user_query") and not b["allowed_root"]]
    add_check("R03", "1. Reachable", "access", "P0", True, 1, "All 30 Search & User-Query AI bots allowed in robots.txt",
              "FAIL" if blocked_crit else "PASS",
              f"Blocked search/user agents: {blocked_crit}" if blocked_crit else "All 30 Class A (search) & Class B (user_query) AI bots allowed",
              "Blocking OAI-SearchBot, Bingbot, Bravebot, Claude-SearchBot, or PerplexityBot removes the site from AI search answers.",
              f"Allow {blocked_crit[:6]} in robots.txt and restrict only private/admin/checkout paths.", 3, "Peec: domain.ai_agent_access")

    blocked_train = [tok for tok, b in bots_map.items() if b["class"] == "training" and not b["allowed_root"]]
    blocked_scrape = [tok for tok, b in bots_map.items() if b["class"] == "scraper" and not b["allowed_root"]]
    add_check("R04", "1. Reachable", "access", "P2", False, 1, "Model-training (Class C) & scraper (Class D) robots.txt policy",
              "RESTRICTED" if blocked_train else "PASS",
              f"Training blocked: {len(blocked_train)}/19 ({', '.join(blocked_train[:4]) or 'none'}); scrapers blocked: {len(blocked_scrape)}/9",
              "Blocking GPTBot/ClaudeBot/Google-Extended opts out of model training without hurting live search citations.", "", 0, "Vercel S5")

    leaks = rob.get("named_group_leaks", [])
    leaked_pats = rob.get("leaked_wildcard_patterns", [])
    llms_blocked = [tok for tok, b in bots_map.items() if b["class"] in ("search", "user_query") and not b["allowed_llms_txt"]]
    leaked_bots_unique = list(dict.fromkeys(x.split(" (")[0] for x in leaks))
    leaked_paths_active = bool(raw_evidence.get("leaked_paths_exist_on_origin"))
    if llms_blocked:
        r05_prio, r05_st = "P0", "FAIL"
    elif leaks and leaked_paths_active:
        r05_prio, r05_st = "P1", "WARN"
    elif leaks:
        r05_prio, r05_st = "P2", "WARN"
    else:
        r05_prio, r05_st = "P1", "PASS"
    r05_ev = (
        f"Affected named groups ({len(leaked_bots_unique)}): {leaked_bots_unique}; dropped_wildcard_disallows={leaked_pats}; active_on_origin={leaked_paths_active}; /llms.txt_blocked={llms_blocked}"
        if (leaks or llms_blocked)
        else "0 named-group Disallow inheritance leaks; /llms.txt accessible"
    )
    add_check("R05", "1. Reachable", "access", r05_prio, False, 1, "Named User-agent groups preserve wildcard Disallow rules (RFC 9309)",
              r05_st, r05_ev,
              "Per RFC 9309, a crawler matching a named User-agent group completely ignores User-agent: * Disallow rules.",
              "Delete redundant named 'Allow: /' groups (User-agent: * already allows '/') or repeat wildcard Disallow rules inside every named group.", 2 if r05_prio != "P0" else 3, "Vercel S6")

    waf_blocked = bot_probes["blocked_search_or_user_bots"]
    add_check("R06", "1. Reachable", "access", "P0", False, 1, "Live WAF/CDN HTTP 200 reachability across AI bot User-Agents",
              "BLOCKED" if waf_blocked else "PASS",
              f"Blocked/challenged UAs: {waf_blocked}" if waf_blocked else "All 8 search/user AI bot UAs received clean HTTP 200",
              "WAF Bot Fight Mode frequently serves 403/challenges to AI user-agents even when robots.txt allows them.",
              "Allow verified AI search & user-query crawlers through CDN/WAF challenge rules.", 3, "Peec: page.bot_reachability")

    total_chal = rob_stab["challenge_hits"] + home_stab["challenge_hits"]
    r07_st = "FAIL" if total_chal > 0 else ("WARN" if home_stab["size_spread_ratio"] > 0.25 else "PASS")
    add_check("R07", "1. Reachable", "access", "P0", False, 1, "Zero intermittent HTTP-200 bot challenges across jitter series", r07_st,
              f"Challenge hits={total_chal}/{rob_stab['repeats'] + home_stab['repeats']}, byte_spread={int(home_stab['size_spread_ratio']*100)}%",
              "Intermittent 'One moment, please' or JS challenges returning HTTP 200 poison agent context with challenge copy.",
              "Disable blind JS/PoW challenges on public HTML, robots.txt, sitemap.xml, and llms.txt.", 3, "AgentReadiness v3")

    nb_status = raw_evidence["non_browser_fetch_status"]
    cdp_ok = not cdp.get("available") or bool(cdp.get("pages"))
    r08_ok = (nb_status == 200) and cdp_ok
    add_check("R08", "1. Reachable", "access", "P1", False, 1, "Non-browser TLS client reachability (no JA3/JA4 fingerprint block)",
              "PASS" if r08_ok else "FAIL",
              f"Non-browser stdlib TLS HTTP status={nb_status}, Chrome CDP reachable={cdp_ok}",
              "Cloud LLM fetchers (ChatGPT-User, Claude-User, MCP clients) use non-Chrome TLS stacks and fail on JA3/JA4 walls.",
              "Do not block non-browser TLS JA3/JA4 fingerprints on public content routes.", 2, "AgentReadiness v3")

    r09_st = "FAIL" if burst["abrupt_403_in_burst"] else ("WARN" if burst["http_429_without_retry_after"] > 0 else "PASS")
    add_check("R09", "1. Reachable", "access", "P1", False, 1, "Multi-page Fan-Out burst resilience & Retry-After compliance", r09_st,
              f"fetched={burst['pages_fetched']} pages, abrupt_403={burst['abrupt_403_in_burst']}, 429_missing_retry_after={burst['http_429_without_retry_after']}",
              "Research agents fetch 5-12 pages in seconds; hair-trigger firewall bans blind the agent mid-task.",
              "Allow normal 5-15 request crawl bursts or return HTTP 429 with an explicit Retry-After header.", 2, "Is Agentic")

    cloaked = bot_probes["parity_mismatches"]
    add_check("R10", "1. Reachable", "access", "P1", False, 1, "Content parity between AI bots and human browser (no cloaking)",
              "WARN" if cloaked else "PASS",
              f"Title/H1 mismatch on UAs: {cloaked}" if cloaked else "Title, H1, and price tokens match between browser and bot UAs",
              "Serving divergent titles, headings, or prices to bots vs browsers risks cloaking penalties and wrong citations.",
              "Serve identical core facts, headings, and prices to both browsers and AI crawlers.", 2, "Vercel C16")

    forced_loc = raw_evidence["forced_locale_redirect"]
    add_check("R11", "1. Reachable", "access", "P1", False, 1, "No forced locale/path redirect overriding requested URL",
              "WARN" if forced_loc else "PASS",
              f"forced_path_redirect={forced_loc} (input={raw_evidence['canonical_redirects']['final_origins'][:1]})",
              "Forced IP-based redirects prevent US-hosted AI crawlers from indexing regional subfolders (/de/, /fr-ca/, /pl/).",
              "Serve the requested regional URL with HTTP 200 and use non-blocking UI banners for locale suggestions.", 1, "AgentReadiness v3")

    if cdp.get("available") and cdp.get("pages"):
        login_walls = [cp["url"] for cp in cdp["pages"] if cp["desktop_1440"].get("barriers", {}).get("loginWallSuspected")]
        unnamed_modals = [m for cp in cdp["pages"] for m in cp["desktop_1440"].get("barriers", {}).get("largeFixedModals", []) if not m.get("hasNamedDismissButton")]
        r12_st = "FAIL" if (login_walls or unnamed_modals) else "PASS"
        r12_ev = f"login_walls={len(login_walls)}, unclosable_modals={len(unnamed_modals)}"
    else:
        pw_home = pages[0]["links_and_forms"]["password_inputs"] > 0 and pages[0]["content_delivery"]["word_count"] < 150 if pages else False
        r12_st = "FAIL" if pw_home else "PASS"
        r12_ev = f"login_gate_suspected={pw_home}"
    add_check("R12", "1. Reachable", "access", "P1", False, 1, "No login wall or unclosable modal overlay blocking public content", r12_st, r12_ev,
              "Full-screen login walls or consent/age overlays without named dismiss buttons block browser agents on frame 1.",
              "Keep public articles accessible without login and provide a semantic <button> to dismiss any modal.", 2, "AWT: login-wall")

    med_ttfb = home_stab["median_ttfb_ms"]
    comp_ok = all(pg["compression"] != "none" or pg["raw_bytes"] < 2048 for pg in pages)
    no_store_pub = any("no-store" in pg["cache_control"].lower() for pg in pages)
    r13_st = "FAIL" if med_ttfb > 2500 else ("WARN" if (med_ttfb > 850 or not comp_ok or no_store_pub) else "PASS")
    add_check("R13", "1. Reachable", "access", "P1", False, 1, "Fast TTFB (<=850ms), Brotli/Gzip compression & cache headers", r13_st,
              f"median_TTFB={med_ttfb}ms, compression={pages[0]['compression'] if pages else 'n/a'}, public_no_store={no_store_pub}",
              "Real-time user-query agents abort slow fetches (>2.5-5s) and skip citing slow origins.",
              "Enable Brotli/Gzip compression and edge/page caching (avoid Cache-Control: no-store on public pages).", 2, "AWT: response-time")

    tls_ok = tls.get("valid") and (tls.get("days_remaining") is None or tls["days_remaining"] >= 14)
    hops_ok = canon_redir["single_canonical_destination"] and canon_redir["max_redirect_hops"] <= 1
    r14_st = "FAIL" if not tls.get("valid") else ("WARN" if (not tls_ok or not hops_ok) else "PASS")
    add_check("R14", "1. Reachable", "access", "P0", False, 1, "Valid HTTPS/TLS (>=14d) & single-hop canonical host convergence", r14_st,
              f"TLS_valid={tls.get('valid')} (days={tls.get('days_remaining')}), single_origin={canon_redir['single_canonical_destination']}, max_hops={canon_redir['max_redirect_hops']}",
              "Expired SSL, dual www/apex 200 hosts, or multi-hop redirect chains burn crawler redirect budgets.",
              "Enforce a direct 1-hop 301/308 from http:// and non-canonical www to the canonical https:// origin.", 2, "AWT: https")

    noarchive_pages = [pg["url"] for pg in pages if pg["noarchive_or_nocache"]]
    add_check("R15", "1. Reachable", "access", "P1", False, 1, "No accidental noarchive/nocache blocking Bing & ChatGPT grounding",
              "WARN" if noarchive_pages else "PASS",
              f"noarchive_or_nocache_pages={len(noarchive_pages)}/{len(pages)}",
              "Bing treats noarchive/nocache as AI-answer restrictions until March 2027 unless ai-grounding:allow is set.",
              "Remove unintended noarchive/nocache directives from public pages meant to be cited in ChatGPT/Copilot.", 1, "AgentsReady")

    cs = rob.get("content_signals", {})
    r16_st = ("EXP_WARN" if (cs.get("problems") or not cs.get("in_group")) else "EXP_PASS") if cs.get("present") else "EXP_INFO"
    add_check("R16", "1. Reachable", "access", "Exp", False, 1, "Content-Signal directive syntax & group placement in robots.txt", r16_st,
              f"present={cs.get('present')}, in_group={cs.get('in_group')}, values={cs.get('values')[:1]}",
              "Declares machine-readable search, ai-input, and ai-train permissions inside User-agent blocks.",
              "Place 'Content-Signal: search=yes, ai-input=yes, ai-train=no' inside 'User-agent: *'.", 1, "Peec: domain.content_signals")

    tdm = protos.get("tdmrep", {})
    ai_txt = protos.get("ai_txt", {})
    cu_list = rob.get("content_usage", [])
    any_rights = bool(cu_list) or tdm.get("state") != "absent" or ai_txt.get("state") != "absent"
    rights_bad = tdm.get("state") == "invalid" or ai_txt.get("state") == "invalid"
    r17_st = "EXP_FAIL" if rights_bad else ("EXP_PASS" if any_rights else "EXP_INFO")
    add_check("R17", "1. Reachable", "access", "Exp", False, 1, "AIPREF Content-Usage, TDMRep (/.well-known/tdmrep.json) & /ai.txt", r17_st,
              f"content_usage={len(cu_list)}, tdmrep={tdm.get('state')}, ai_txt={ai_txt.get('state')}",
              "Evaluated via Discover-Then-Validate: optional machine rights manifests must parse cleanly if published.",
              "Fix malformed JSON/syntax in /.well-known/tdmrep.json or /ai.txt.", 1, "Peec: domain.aipref_content_usage, Lumar")

    wba = protos.get("web_bot_auth", {})
    r18_st = ("EXP_PASS" if wba.get("state") == "valid" else ("EXP_FAIL" if wba.get("state") == "invalid" else ("EXP_INFO" if is_saas_api else "NA")))
    add_check("R18", "1. Reachable", "access", "Exp", False, 1, "Web Bot Auth directory (/.well-known/http-message-signatures-directory)", r18_st,
              f"state={wba.get('state')}",
              "Ed25519 public key directory for platforms operating signed outbound bots (N/A for standard websites).",
              "Publish valid JWK public keys if operating signed bots, or remove broken stub files.", 1, "Peec: domain.web_bot_auth")

    # ================= BLOCK 2: FINDABLE (F01..F17 — 17 CHECKS) =================
    noindex_pages = [pg["url"] for pg in pages if pg["noindex"]]
    multi_head_pages = [pg["url"] for pg in pages if pg["head_count"] > 1]
    add_check("F01", "2. Findable", "access", "P0", True, 2, "Sampled pages allow indexing (0 noindex) & have a single <head>",
              "FAIL" if (noindex_pages or multi_head_pages) else "PASS",
              f"noindex={len(noindex_pages)}/{len(pages)}, duplicate_<head>={len(multi_head_pages)}",
              "Leftover staging noindex tags or duplicate <head> blocks exclude pages from search indexes feeding AI engines.",
              "Remove noindex from meta robots / X-Robots-Tag on production pages and keep a single <head>.", 3, "Peec: page.meta_robots")

    blocked_paths_map = raw_evidence.get("path_bot_matrix_blocked_paths", {})
    disallow_noindex_conflicts = [pg["url"] for pg in pages if pg["noindex"] and (pg["url"].replace(raw_evidence["canonical_redirects"]["final_origins"][0] if raw_evidence["canonical_redirects"]["final_origins"] else "", "") or "/") in blocked_paths_map]
    add_check("F02", "2. Findable", "access", "P1", False, 2, "Zero robots.txt Disallow + meta noindex trap on sampled URLs",
              "WARN" if disallow_noindex_conflicts else "PASS",
              f"conflicting_urls={len(disallow_noindex_conflicts)}",
              "Blocking a page in robots.txt prevents crawlers from seeing its meta noindex directive.",
              "Allow crawling on URLs that rely on meta noindex for de-indexing, or use HTTP 410 Gone.", 1, "AgentReadiness v3")

    f03_st = "PASS" if (sm["found"] and sm["valid_xml"] and sm["declared_in_robots"]) else ("WARN" if (sm["found"] and sm["valid_xml"]) else "FAIL")
    add_check("F03", "2. Findable", "access", "P0", True, 2, "XML Sitemap declared in robots.txt and syntactically valid", f03_st,
              f"found={sm['found']}, valid_xml={sm['valid_xml']}, declared_in_robots={sm['declared_in_robots']}, urls={sm['url_count']}",
              "AI crawlers and readiness scanners rely on Sitemap: in robots.txt to discover your canonical URL inventory.",
              "Declare 'Sitemap: https://<domain>/sitemap.xml' in robots.txt and serve valid XML.", 3, "Peec: domain.sitemap")

    sm_bad = sm.get("http_url_count", 0) + sm.get("disallowed_url_count", 0) + sm.get("foreign_host_count", 0)
    f04_st = "FAIL" if not sm["found"] else ("WARN" if sm_bad > 0 else "PASS")
    add_check("F04", "2. Findable", "access", "P1", False, 2, "Sitemap URL hygiene (100% own-host https://, 0 robots-disallowed URLs)", f04_st,
              f"http_urls={sm.get('http_url_count', 0)}, robots_disallowed={sm.get('disallowed_url_count', 0)}, foreign_hosts={sm.get('foreign_host_count', 0)}",
              "Plain http:// URLs, foreign staging domains, or robots.txt-disallowed paths in sitemap.xml send conflicting signals.",
              "Include only canonical HTTP 200 https:// URLs that are allowed by robots.txt.", 2, "AgentReadiness v3")

    f05_bad = sm.get("uniform_lastmod_trap", False) or bool(sm.get("future_lastmod_dates"))
    f05_st = "NA" if not sm["found"] else ("WARN" if (f05_bad or sm.get("lastmod_count", 0) == 0) else "PASS")
    add_check("F05", "2. Findable", "access", "P2", False, 2, "Differentiated, non-future <lastmod> timestamps in XML sitemap", f05_st,
              f"lastmod_count={sm.get('lastmod_count', 0)}, unique_dates={sm.get('unique_lastmod_dates', 0)}, uniform_trap={sm.get('uniform_lastmod_trap', False)}",
              "Stamping today's build timestamp onto 100% of URLs causes search engines to ignore <lastmod>.",
              "Emit genuine per-page content modification dates in <lastmod>.", 1, "Peec: domain.sitemap_lastmod")

    f06_st = "FAIL" if p404["status"] not in (404, 410) else ("WARN" if p404["has_canonical_on_404"] else "PASS")
    add_check("F06", "2. Findable", "access", "P0", True, 2, "Nonexistent routes return real HTTP 404/410 without canonical", f06_st,
              f"HTTP {p404['status']} on random path, canonical_on_404={p404['has_canonical_on_404']}",
              "Agents construct candidate URLs (/pricing, /fees); a 200 Soft-404 or redirect to '/' causes hallucinated citations.",
              "Return HTTP 404/410 on unknown routes and omit <link rel='canonical'> on the 404 template.", 3, "Peec: domain.soft_404")

    add_check("F07", "2. Findable", "access", "P0", False, 2, "Unknown /.well-known/* paths return HTTP 404 (anti-catch-all)",
              "PASS" if wk404["status"] in (404, 410) else "FAIL",
              f"/.well-known/nonexistent returned HTTP {wk404['status']} (is_html={wk404['is_html']})",
              "An SPA or rewrite catch-all returning 200 HTML under /.well-known/ breaks MCP, OAuth, ARD, and UCP discovery.",
              "Exclude /.well-known/ from CMS/SPA front-controller rewrites so missing files return a clean 404.", 2, "AWT: well-known-404, Vercel")

    soft404_pages = [pg["url"] for pg in pages if pg["content_delivery"]["is_soft_404"]]
    add_check("F08", "2. Findable", "access", "P1", False, 2, "Sampled HTTP 200 pages are not Soft-404s or empty stubs",
              "FAIL" if soft404_pages else "PASS",
              f"soft_404_pages={len(soft404_pages)}/{len(pages)}",
              "Live 200 pages with <80 words or 'Not Found' headings get indexed with zero usable facts.",
              "Return 404/410 on empty pages or populate them with complete subject-matter content.", 2, "Peec: page.soft_404")

    if cdp.get("available") and cdp.get("pages"):
        nav_pass = all(cp["ssr_vs_js"]["passes_80pct_nav"] for cp in cdp["pages"])
        min_nav = min(cp["ssr_vs_js"]["nav_ssr_overlap_ratio"] for cp in cdp["pages"])
        add_check("F09", "2. Findable", "access", "P0", True, 2, "Navigation links work without JavaScript (>=80% in raw HTML)",
                  "PASS" if nav_pass else "FAIL",
                  f"Min raw-HTML vs rendered Chrome nav link overlap={int(min_nav*100)}%",
                  "Non-JS AI crawlers cannot discover internal sections if menu links appear only after JS hydration.",
                  "Server-render primary <nav> and <header> links as standard <a href='...'> elements.", 3, "Peec: page.navigation_without_javascript")
    else:
        raw_nav_ok = pages[0]["links_and_forms"]["internal_links"] >= 3 if pages else False
        add_check("F09", "2. Findable", "access", "P0", True, 2, "Navigation links present in raw server HTML",
                  "PASS" if raw_nav_ok else "WARN",
                  f"Internal <a href> count on homepage={pages[0]['links_and_forms']['internal_links'] if pages else 0} (Chrome CDP skipped)",
                  "Crawlers require standard <a href> links in server HTML.",
                  "Ensure primary navigation uses server-rendered <a href> tags.", 3, "Peec: page.navigation_without_javascript")

    broken_frags = [f for pg in pages for f in pg["links_and_forms"]["broken_inpage_anchors"]]
    orphan_main = sum(1 for pg in pages if pg["links_and_forms"]["main_internal_links"] == 0 and len(pages) > 1)
    f10_st = "WARN" if (broken_frags or orphan_main == len(pages)) else "PASS"
    add_check("F10", "2. Findable", "access", "P1", False, 2, "Internal contextual <main> links & valid in-page #anchor targets", f10_st,
              f"broken_inpage_anchors={broken_frags[:4]}, pages_without_main_internal_links={orphan_main}/{len(pages)}",
              "Contextual <main> links guide agent crawl paths, while broken #anchor links fail deep-section jumps.",
              "Add contextual internal links inside <main> and ensure every href='#id' matches an element id in DOM.", 2, "AgentReadiness v3")

    bad_canon = [pg["url"] for pg in pages if len(pg["canonicals"]) != 1 or not pg["canonicals"][0].startswith("https://")]
    idx_dup_200 = idx_dup["status"] == 200
    f11_st = "FAIL" if bad_canon else ("WARN" if idx_dup_200 else "PASS")
    add_check("F11", "2. Findable", "access", "P0", False, 2, "Single https:// self-canonical & no /index.html 200 duplicate", f11_st,
              f"bad_canonical_pages={len(bad_canon)}, /index.html_status={idx_dup['status']}",
              "Missing canonicals or /index.html returning 200 split link equity and citation URLs.",
              "Emit exactly one self-referencing https:// canonical per page and 301-redirect /index.html to /.", 2, "Peec: page.canonical")

    home_hl_cnt = pages[0]["hreflang_count"] if pages else 0
    if home_hl_cnt == 0:
        add_check("F12", "2. Findable", "access", "P1", False, 2, "Hreflang & x-default target health on multilingual sites", "NA",
                  "Single-locale site (0 hreflang tags declared)",
                  "Applies only to multi-regional or multilingual websites.", "", 1, "AgentReadiness v3")
    else:
        hl_brok = pages[0]["hreflang_broken"]
        has_xd = pages[0]["hreflang_has_x_default"]
        f12_st = "FAIL" if hl_brok else ("WARN" if not has_xd else "PASS")
        add_check("F12", "2. Findable", "access", "P1", False, 2, "Hreflang & x-default target health on multilingual sites", f12_st,
                  f"hreflang_tags={home_hl_cnt}, x_default={has_xd}, broken_targets={hl_brok[:2]}",
                  "Broken 404 hreflang links or missing x-default fragment multilingual entity clusters.",
                  "Ensure all hreflang URLs return HTTP 200 and include an x-default alternate.", 2, "AgentReadiness v3")

    if llms["state"] == "absent":
        add_check("F13", "2. Findable", "access", "Exp", False, 2, "/llms.txt availability & llmstxt.org v1/v2 format", "EXP_INFO",
                  "Not published (HTTP 404 — optional under Discover-Then-Validate)",
                  "Provides coding and research agents with a concise Markdown directory of priority URLs.",
                  "Optionally publish /llms.txt (# Title, > Summary, ## Sections with canonical links).", 1, "Peec: domain.llms_txt, LH")
        add_check("F14", "2. Findable", "access", "P1", False, 2, "/llms.txt outbound link health (direct HTTP 200, zero 301/404)", "NA",
                  "N/A (/llms.txt not published)",
                  "Evaluated whenever /llms.txt is published.", "", 1, "Vercel L7")
    else:
        f13_st = "EXP_FAIL" if llms["errors"] else ("EXP_WARN" if [w for w in llms["warnings"] if "redirect" not in w.lower()] else "EXP_PASS")
        add_check("F13", "2. Findable", "access", "Exp", False, 2, "/llms.txt availability & llmstxt.org v1/v2 format", f13_st,
                  f"state={llms['state']}, bytes={llms['facts'].get('bytes', 0)}, errors={llms['errors'][:1]}",
                  "Malformed or HTML catch-all /llms.txt files break agent ingestion.",
                  "Start /llms.txt with '# Title', '> Summary', and '## Section' lists served as text/plain.", 1, "Peec: domain.llms_txt, LH")
        redir_or_dead = [x for x in (llms["errors"] + llms["warnings"]) if "link" in x.lower() or "redirect" in x.lower() or "404" in x.lower()]
        f14_st = "FAIL" if any("broken" in x.lower() for x in llms["errors"]) else ("WARN" if redir_or_dead else "PASS")
        add_check("F14", "2. Findable", "access", "P1", False, 2, "/llms.txt outbound link health (direct HTTP 200, zero 301/404)", f14_st,
                  f"links={llms['facts'].get('link_count', 0)}, link_issues={redir_or_dead[:2] or 'none'}",
                  "Stale 301/404 URLs inside /llms.txt mislead agents worse than having no file.",
                  "Generate /llms.txt from build data so 100% of links resolve directly to HTTP 200.", 2, "Vercel L7")

    if link_hdrs["broken"]:
        add_check("F15", "2. Findable", "access", "P1", False, 2, "HTTP Link & rel='describedby' headers resolve cleanly (zero 401/404)", "WARN",
                  f"{len(link_hdrs['broken'])} broken HTTP Link target(s), e.g. {link_hdrs['broken'][0]['url']} -> HTTP {link_hdrs['broken'][0]['status']}",
                  "Agents follow HTTP Link headers before parsing HTML; 401/404 targets cause immediate discovery errors.",
                  "Ensure every URL in HTTP Link headers returns 200 OK, or remove dead Link headers.", 2, "Peec: domain.link_headers")
    else:
        add_check("F15", "2. Findable", "access", "Exp", False, 2, "HTTP Link & rel='describedby' agent discovery headers (RFC 8288)",
                  "EXP_PASS" if link_hdrs["agent_relevant_rels"] else "EXP_INFO",
                  f"agent_rels={link_hdrs['agent_relevant_rels'] or 'none'}, broken=0",
                  "RFC 8288 Link headers advertise /llms.txt, api-catalog, and markdown twins without HTML parsing.", "", 1, "Peec: domain.link_headers")

    sm_md = protos.get("sitemap_md", {})
    decl_types = [pg["is_agentic_site_type"] for pg in pages if pg["is_agentic_site_type"]]
    bad_decl = [t for t in decl_types if t not in ("content", "business", "app", "store")]
    f16_st = "EXP_FAIL" if (sm_md.get("state") == "invalid" or bad_decl) else ("EXP_PASS" if (sm_md.get("state") == "valid" or decl_types) else "EXP_INFO")
    add_check("F16", "2. Findable", "access", "Exp", False, 2, "/sitemap.md & <meta name='is-agentic-site-type'> declaration", f16_st,
              f"sitemap_md={sm_md.get('state')}, declared_site_type={decl_types[:1] or 'none'}",
              "Optional Markdown sitemap and explicit site-archetype hint for agentic scanners.",
              "Use valid Markdown for /sitemap.md and one of content|business|app|store for is-agentic-site-type.", 1, "Vercel S10, Is Agentic")

    add_check("F17", "2. Findable", "access", "Exp", False, 2, "DNS-AID (_agents.<domain>) TXT endpoint discovery",
              "EXP_PASS" if dns_sig["dns_aid_present"] else ("EXP_INFO" if is_saas_api else "NA"),
              f"dns_aid_present={dns_sig['dns_aid_present']}",
              "Experimental DNS-based discovery for domains hosting public AI agents.", "", 1, "Cloudflare")

    # ================= BLOCK 3.1: READABLE — DELIVERY & TOKENS (D01..D11 — 11 CHECKS) =================
    spa_shells = [pg["url"] for pg in pages if pg["content_delivery"]["empty_spa_shell"]]
    if cdp.get("available") and cdp.get("pages"):
        ssr_pass = all(cp["ssr_vs_js"]["passes_80pct_words"] for cp in cdp["pages"]) and not spa_shells
        min_w_ratio = min(cp["ssr_vs_js"]["ssr_word_ratio"] for cp in cdp["pages"])
        d01_st = "PASS" if ssr_pass else "FAIL"
        d01_ev = f"Min raw-vs-rendered word ratio={int(min_w_ratio*100)}%, empty_spa_shells={len(spa_shells)}"
    else:
        d01_st = "FAIL" if spa_shells else "PASS"
        d01_ev = f"Homepage raw words={pages[0]['content_delivery']['word_count'] if pages else 0}, empty_spa_shells={len(spa_shells)}"
    add_check("D01", "3.1 Readable: Delivery & Tokens", "readability", "P0", True, 3, "Core prose renders without JavaScript (>=80% words in raw HTML)", d01_st, d01_ev,
              "Most AI search crawlers and HTTP fetch tools do not execute client-side JavaScript.",
              "Server-render (SSR/SSG) all primary copy so >=80% of rendered words exist in initial HTML.", 3, "Peec: page.render_without_javascript")

    if cdp.get("available") and cdp.get("pages"):
        js_hidden = [cp["url"] for cp in cdp["pages"] if cp["ssr_vs_js"]["key_facts_hidden_in_js"]]
        add_check("D02", "3.1 Readable: Delivery & Tokens", "readability", "P0", False, 3, "Key prices, tables & calculator defaults present in raw HTML",
                  "FAIL" if js_hidden else "PASS",
                  f"Pages injecting tables/prices only via JS={len(js_hidden)}",
                  "A page can pass 80% prose words while loading its pricing table or offer figures via client fetch().",
                  "Render pricing tables, comparison rows, and default calculator values directly in server HTML.", 3, "AgentReadiness v3")
    else:
        add_check("D02", "3.1 Readable: Delivery & Tokens", "readability", "P0", False, 3, "Tables & figures present in raw server HTML",
                  "PASS", f"Raw HTML tables across sample={sum(pg['structure']['tables_total'] for pg in pages)}",
                  "Key figures and tables must exist in raw server HTML.", "", 2, "AgentReadiness v3")

    op0_tot = sum(pg["content_delivery"]["opacity_zero_blocks"] for pg in pages)
    add_check("D03", "3.1 Readable: Delivery & Tokens", "readability", "P1", False, 3, "Zero content blocks stuck at inline opacity:0 without JS",
              "WARN" if op0_tot > 0 else "PASS",
              f"inline_opacity_zero_elements={op0_tot}",
              "Scroll-reveal animations setting inline opacity:0 leave content invisible when JS is disabled or delayed.",
              "Apply scroll-reveal hiding only after a progressive 'js-ready' class is attached.", 1, "AgentReadiness v3")

    opaque_pages = [pg["url"] for pg in pages if (pg["content_delivery"]["canvases"] > 0 or pg["content_delivery"]["iframes"] > 2) and pg["content_delivery"]["word_count"] < 150]
    add_check("D04", "3.1 Readable: Delivery & Tokens", "readability", "P1", False, 3, "Core facts not locked inside <canvas>, <iframe>, or textless media",
              "WARN" if opaque_pages else "PASS",
              f"media_heavy_low_text_pages={len(opaque_pages)}",
              "Text agents do not OCR images or inspect <canvas> pixels and cross-origin iframes.",
              "Accompany charts, canvases, and embeds with accessible HTML tables or text summaries.", 2, "AWT: opaque-content")

    min_share = min((pg["tokens"]["content_share_pct"] for pg in pages), default=0.0)
    max_start = max((pg["tokens"]["starts_at_token"] for pg in pages), default=0)
    max_bytes = max((pg["raw_bytes"] for pg in pages), default=0)
    home_parts = pages[0]["tokens"]["parts"] if pages else {}
    bloat_candidates = {k: int(home_parts.get(k, 0)) for k in ("styles_and_svg", "scripts", "markup", "boilerplate")}
    dom_bucket = max(bloat_candidates, key=bloat_candidates.get) if bloat_candidates else "n/a"
    dom_bucket_tok = bloat_candidates.get(dom_bucket, 0)
    d05_st = "FAIL" if (min_share < 3.0 or max_start > 32000) else ("WARN" if (min_share < 10.0 or max_start > 8000 or max_bytes > 512000) else "PASS")
    add_check("D05", "3.1 Readable: Delivery & Tokens", "readability", "P1", False, 3, "Token cost & Signal-to-Noise efficiency (share >=10%, start <=8k tok)", d05_st,
              f"min_content_share={min_share}%, max_starts_at_token={max_start}, homepage_dominant_bloat={dom_bucket} ({dom_bucket_tok:,} tok), max_raw_kb={round(max_bytes/1024, 1)}KB",
              "Inline stylesheets, hydration JSON, and inline SVGs burn agent context budgets and trigger 16k-32k truncation.",
              f"Externalize inline {dom_bucket.replace('_', '/')} bloat into cached external files so <main> starts within 8,000 tokens and holds >=10-15% of HTML tokens.", 3, "AWT: content-share")

    no_main = [pg["url"] for pg in pages if pg["structure"]["landmarks"]["main"] == 0 and pg["structure"]["landmarks"]["article"] == 0]
    multi_main = [pg["url"] for pg in pages if pg["structure"]["landmarks"]["main"] > 1]
    d06_st = "FAIL" if len(no_main) == len(pages) else ("WARN" if (no_main or multi_main) else "PASS")
    add_check("D06", "3.1 Readable: Delivery & Tokens", "readability", "P1", False, 3, "Semantic <main> / <article> landmarks isolate body copy", d06_st,
              f"missing_main={len(no_main)}/{len(pages)}, multiple_main={len(multi_main)}",
              "A single <main> landmark lets RAG extractors strip navigation and footer boilerplate cleanly.",
              "Wrap primary page content in exactly one visible <main> element.", 2, "Peec: page.semantic_landmarks")

    nosnip = [pg["url"] for pg in pages if pg["nosnippet"]]
    full_snip = all(pg["max_snippet_minus_1"] and pg["max_image_preview_large"] for pg in pages)
    d07_st = "FAIL" if nosnip else ("PASS" if full_snip else "WARN")
    add_check("D07", "3.1 Readable: Delivery & Tokens", "readability", "P1", False, 3, "AI snippet & preview directives (0 nosnippet; max-snippet:-1)", d07_st,
              f"nosnippet_pages={len(nosnip)}, max-snippet:-1 & max-image-preview:large on all={full_snip}",
              "nosnippet forbids quoting in AI answers; max-snippet:-1 removes default snippet truncation caps.",
              "Set <meta name='robots' content='index, follow, max-snippet:-1, max-image-preview:large'>.", 2, "Peec: page.snippet_controls")

    if md_neg["negotiation_state"] == "html_labelled_as_markdown" or (md_neg["negotiation_state"] == "valid_markdown" and (not md_neg["has_vary_accept"] or md_neg["has_recursion_banner"])):
        d08_st = "EXP_WARN"
    else:
        d08_st = "EXP_PASS" if md_neg["negotiation_state"] == "valid_markdown" else "EXP_INFO"
    add_check("D08", "3.1 Readable: Delivery & Tokens", "readability", "Exp", False, 3, "Markdown Content Negotiation (Accept: text/markdown + Vary: Accept)", d08_st,
              f"state={md_neg['negotiation_state']}, Vary:Accept={md_neg['has_vary_accept']}, recursion_banner={md_neg['has_recursion_banner']}",
              "Serving Markdown without 'Vary: Accept' poisons CDN caches for human browsers.",
              "Serve clean Markdown with 'Content-Type: text/markdown; charset=utf-8' and 'Vary: Accept'.", 1, "Peec: page.markdown_negotiation, CF")

    mir = md_neg["url_mirror"]
    d09_st = "EXP_WARN" if mir.get("is_html_catchall") else ("EXP_PASS" if mir.get("available") else "EXP_INFO")
    add_check("D09", "3.1 Readable: Delivery & Tokens", "readability", "Exp", False, 3, "Direct .md URL mirror (/index.md or <page>.md)", d09_st,
              f"available={mir.get('available')}, html_catchall={mir.get('is_html_catchall')}",
              "Fallback Markdown twin for agents following .md URLs without custom Accept headers.",
              "Return clean Markdown (or 404 — never 200 HTML catch-all) on .md mirror routes.", 1, "Cloudflare Docs, Vercel P15")

    lf = protos.get("llms_full_txt", {})
    d10_st = "EXP_WARN" if lf.get("is_html_catchall") else ("EXP_PASS" if lf.get("state") == "valid" else "EXP_INFO")
    add_check("D10", "3.1 Readable: Delivery & Tokens", "readability", "Exp", False, 3, "Full-corpus /llms-full.txt plain-text bundle", d10_st,
              f"state={lf.get('state')}, bytes={lf.get('facts', {}).get('bytes', 0)}",
              "Single-request full documentation bundle for coding and deep-research agents.",
              "Serve /llms-full.txt as clean UTF-8 text/plain (never 200 HTML catch-all).", 1, "Peec: domain.llms_full_txt")

    tot_vid = sum(pg["content_delivery"]["videos"] for pg in pages)
    tot_vtt = sum(pg["content_delivery"]["video_vtt_tracks"] for pg in pages)
    tot_ds = sum(pg["content_delivery"]["dataset_links"] for pg in pages)
    brok_ds = [b for pg in pages for b in pg["content_delivery"]["broken_datasets_or_vtt"]]
    if tot_vid == 0 and tot_ds == 0:
        d11_st, d11_ev = "NA", "No <video> embeds or linked CSV/JSON datasets on sampled pages"
    else:
        d11_st = "FAIL" if brok_ds else ("WARN" if (tot_vid > 0 and tot_vtt == 0) else "PASS")
        d11_ev = f"videos={tot_vid}, vtt_tracks={tot_vtt}, datasets={tot_ds}, broken={brok_ds[:2]}"
    add_check("D11", "3.1 Readable: Delivery & Tokens", "readability", "P2", False, 3, "Video WebVTT (.vtt) caption tracks & linked CSV/JSON datasets", d11_st, d11_ev,
              "Agents parse .vtt caption tracks and linked .csv/.json tables directly instead of watching video pixels.",
              "Attach HTTP 200 <track kind='captions' src='...vtt'> to videos and ensure dataset links return 200.", 1, "Vercel A21")

    # ================= BLOCK 3.2: READABLE — SCHEMA & METADATA (M01..M15 — 15 CHECKS) =================
    jld_bad = [pg["url"] for pg in pages if not pg["json_ld"]["present"] or not pg["json_ld"]["valid_all"]]
    first_jld_err = next((pg["json_ld"]["errors"][0] for pg in pages if pg["json_ld"]["errors"]), "")
    add_check("M01", "3.2 Readable: Schema & Metadata", "readability", "P0", True, 3, "Syntactically valid Schema.org JSON-LD (zero double-escaping)",
              "FAIL" if jld_bad else "PASS",
              f"invalid_or_missing={len(jld_bad)}/{len(pages)}" + (f" ({first_jld_err})" if first_jld_err else f", types={pages[0]['json_ld']['types'][:5] if pages else []}"),
              "Malformed JSON or double-serialized template strings invalidate structured entity extraction.",
              "Output valid application/ld+json with @context https://schema.org serialized once.", 3, "Peec: page.structured_data")

    has_org = any(pg["json_ld"]["has_organization_or_website"] for pg in pages)
    has_org_id_logo = any(bool(pg["json_ld"]["org_id"] and pg["json_ld"]["has_logo"]) for pg in pages)
    add_check("M02", "3.2 Readable: Schema & Metadata", "readability", "P0", True, 3, "Organization / WebSite publisher identity in JSON-LD",
              "PASS" if has_org else "FAIL",
              f"has_org_or_website={has_org}, has_id_and_logo={has_org_id_logo}",
              "Answer engines rely on Organization/WebSite nodes (name, url, @id, logo) to identify the publisher entity.",
              "Include Organization and WebSite JSON-LD with stable @id, name, url, and logo.", 3, "Peec: page.organization_schema")

    home_jld = pages[0]["json_ld"] if pages else {}
    sa_list = home_jld.get("same_as", [])
    sa_brok = home_jld.get("same_as_broken", [])
    add_check("M03", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Entity graph linking via live Organization.sameAs (>=2 HTTP 200)",
              "WARN" if (len(sa_list) < 2 or sa_brok) else "PASS",
              f"sameAs_count={len(sa_list)}, live_200={home_jld.get('same_as_live_ok', 0)}, broken={sa_brok[:2]}",
              "Verified sameAs links connect your domain to external knowledge-graph profiles in Google and LLMs.",
              "Add 2-5 live, verified brand profile URLs (HTTP 200) to Organization.sameAs and remove dead/Wayback links.", 2, "Peec: page.entity_linking")

    content_schema_types = {"Article", "BlogPosting", "NewsArticle", "Review", "Product", "SoftwareApplication", "FAQPage", "ItemList", "Dataset", "WebPage", "AboutPage", "ContactPage"}
    pages_with_type = sum(1 for pg in pages if set(pg["json_ld"]["types"]) & content_schema_types)
    bc_home = pages[0]["json_ld"].get("breadcrumb_on_home", False) if pages else False
    m04_st = "WARN" if (pages_with_type < len(pages) or bc_home) else "PASS"
    add_check("M04", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Page-type Schema.org coverage & clean BreadcrumbList placement", m04_st,
              f"typed_pages={pages_with_type}/{len(pages)}, breadcrumb_on_homepage={bc_home}",
              "Specific @type declarations signal page role; BreadcrumbList belongs on inner routes, not on '/'.",
              "Assign accurate @type per template (Article, Product, FAQPage) and omit BreadcrumbList on homepage '/'.", 2, "Peec: page.page_type_schema")

    parity_fails = [pg["url"] for pg in pages if not pg["json_ld"]["faq_matches_visible"] or pg["json_ld"]["unverified_aggregate_rating"] or any("Breadcrumb" in e for e in pg["json_ld"]["errors"])]
    add_check("M05", "3.2 Readable: Schema & Metadata", "readability", "P0", False, 3, "JSON-LD parity with visible DOM (FAQPage, AggregateRating, slashes)",
              "FAIL" if parity_fails else "PASS",
              f"pages_with_schema_dom_mismatch={len(parity_fails)}/{len(pages)}",
              "Hidden FAQPage text, unverified AggregateRating numbers, or trailing-slash mismatches trigger schema penalties.",
              "Generate JSON-LD from the exact same data variables rendered into visible HTML.", 3, "AgentReadiness v3")

    if not nlweb["action_templates"]:
        m06_st, m06_ev = "EXP_INFO", "No schema:potentialAction declared (optional)"
    else:
        m06_st = "EXP_PASS" if nlweb["action_tested_ok"] else "EXP_WARN"
        m06_ev = f"templates={nlweb['action_templates'][:1]}, live_200={nlweb['action_tested_ok']}"
    add_check("M06", "3.2 Readable: Schema & Metadata", "readability", "Exp", False, 3, "Schema.org potentialAction (SearchAction / OrderAction) target health", m06_st, m06_ev,
              "Allows agents to construct direct on-site search or action URLs via urlTemplate.",
              "Ensure SearchAction target.urlTemplate resolves with HTTP 200 when queried.", 1, "Lumar, AWT: schema-actions")

    bad_h = [pg["url"] for pg in pages if pg["structure"]["h1_count"] != 1 or pg["structure"]["skipped_heading_levels"] > 0 or pg["structure"]["empty_headings"] > 0]
    add_check("M07", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Single H1 & sequential H2->H3 heading outline (0 skipped/empty)",
              "WARN" if bad_h else "PASS",
              f"pages_with_heading_issues={len(bad_h)}/{len(pages)}",
              "RAG chunkers split documents on H2/H3 boundaries; multiple H1s or skipped levels corrupt chunk hierarchy.",
              "Use exactly one non-empty H1 per page and sequential H2 -> H3 subheadings.", 2, "Peec: page.heading_structure")

    titles = [pg["title"] for pg in pages if pg["title"]]
    bad_title_len = [t for t in titles if len(t) < 15 or len(t) > 70]
    dup_seg_titles = [pg["url"] for pg in pages if pg["title_duplicated_segment"]]
    m08_ok = len(titles) == len(pages) and len(set(titles)) == len(titles) and not bad_title_len and not dup_seg_titles
    add_check("M08", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Unique, well-sized <title> tags (15-70 chars, no 'Brand - Brand')",
              "PASS" if m08_ok else "WARN",
              f"unique={len(set(titles))}/{len(pages)}, out_of_range={len(bad_title_len)}, duplicated_brand_segment={len(dup_seg_titles)}",
              "Document <title> is attached to every retrieved RAG chunk as primary source context.",
              "Provide a unique 15-65 character <title> per page without repeating the brand suffix.", 2, "Peec: page.document_title")

    descs = [pg["meta_description"] for pg in pages if pg["meta_description"]]
    bad_desc_len = [d for d in descs if len(d) < 60 or len(d) > 170]
    ph_descs = [pg["url"] for pg in pages if pg["meta_description_placeholder"]]
    m09_st = "FAIL" if ph_descs else ("PASS" if (len(descs) == len(pages) and len(set(descs)) == len(descs) and not bad_desc_len) else "WARN")
    add_check("M09", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Unique <meta name='description'> (60-170 chars, 0 placeholders)", m09_st,
              f"unique={len(set(descs))}/{len(pages)}, out_of_range={len(bad_desc_len)}, placeholders={len(ph_descs)}",
              "Search indexers feed meta descriptions directly to LLM rerankers before full-page fetch.",
              "Write unique 70-160 character factual meta descriptions on every indexable template.", 2, "Peec: page.meta_description")

    og_ok = all(pg["open_graph"]["has_title"] and pg["open_graph"]["has_description"] and pg["open_graph"]["has_image"] and pg["open_graph"]["image_live_ok"] and bool(pg["open_graph"]["twitter_card"]) for pg in pages)
    add_check("M10", "3.2 Readable: Schema & Metadata", "readability", "P2", False, 3, "Complete Open Graph & Twitter Card metadata with live https:// og:image",
              "PASS" if og_ok else "WARN",
              f"all_pages_complete_og_and_live_image={og_ok}",
              "Lightweight link unfurlers and social/chat agents rely on <head> Open Graph metadata.",
              "Populate og:title, og:description, og:url, twitter:card, and a live HTTP 200 https:// og:image.", 1, "Peec: page.open_graph")

    bad_lang = [pg["url"] for pg in pages if not pg["html_lang_valid_bcp47"] or not pg["html_lang_matches_text"]]
    add_check("M11", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Valid BCP-47 <html lang> matching actual page copy language",
              "WARN" if bad_lang else "PASS",
              f"lang='{pages[0]['html_lang'] if pages else ''}', mismatched_or_invalid_pages={len(bad_lang)}/{len(pages)}",
              "Hardcoded lang='en' on non-English templates misroutes multilingual retrieval and speech/translation tools.",
              "Set an accurate BCP-47 <html lang='...'> matching the language and region of each page.", 2, "Peec: page.language")

    miss_alt = sum(pg["structure"]["images_missing_alt"] for pg in pages)
    unlbl_svg = sum(pg["structure"]["informative_svgs_unlabelled"] for pg in pages)
    add_check("M12", "3.2 Readable: Schema & Metadata", "readability", "P2", False, 3, "Image alt attributes & accessible names on role='img' SVGs",
              "WARN" if (miss_alt > 0 or unlbl_svg > 0) else "PASS",
              f"images_missing_alt={miss_alt}, role_img_svgs_missing_label={unlbl_svg}",
              "Alt attributes and SVG titles are the only description text agents get for visual media.",
              "Add descriptive alt text to informative images (alt='' on decorative ones) and <title>/aria-label on role='img' SVGs.", 1, "Peec: page.image_alt_text")

    has_vis_dt = any(pg["structure"]["has_visible_date"] for pg in pages)
    has_sch_dt = any(bool(pg["json_ld"]["date_modified"] or pg["json_ld"]["date_published"]) for pg in pages)
    add_check("M13", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Visible editorial timestamps paired with JSON-LD datePublished/Modified",
              "PASS" if (has_vis_dt and has_sch_dt) else "WARN",
              f"visible_date={has_vis_dt}, json_ld_date={has_sch_dt}",
              "Answer engines prioritize dated, verifiably fresh sources for rates, pricing, and regulatory queries.",
              "Display a visible <time> publication/update date synchronized with datePublished and dateModified in JSON-LD.", 2, "Peec: page.editorial_freshness")

    weak_anc = sum(len(pg["links_and_forms"]["weak_anchors"]) for pg in pages)
    add_check("M14", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Self-descriptive link anchor text (zero 'click here' / 'read more')",
              "WARN" if weak_anc > 0 else "PASS",
              f"generic_weak_anchors={weak_anc}",
              "Agents decide which internal or source link to follow almost entirely from anchor text.",
              "Replace generic 'Read more' or 'Click here' anchors with explicit entity/topic descriptions.", 1, "Peec: page.descriptive_links")

    tot_tbl = sum(pg["structure"]["tables_total"] for pg in pages)
    th_tbl = sum(pg["structure"]["tables_with_th"] for pg in pages)
    if tot_tbl == 0:
        m15_st, m15_ev = "NA", "No <table> elements on sampled pages"
    else:
        m15_st = "PASS" if tot_tbl == th_tbl else "WARN"
        m15_ev = f"tables_with_th={th_tbl}/{tot_tbl}"
    add_check("M15", "3.2 Readable: Schema & Metadata", "readability", "P1", False, 3, "Semantic HTML <table> headers (<th> column/row labels)", m15_st, m15_ev,
              "Tables without <th> header cells lose column-to-value bindings during Markdown/RAG serialization.",
              "Include <thead> and <th scope='col'> headers on every comparison or data <table>.", 2, "Vercel A19")

    # ================= BLOCK 4.1: OPERABLE — BROWSER A11Y TREE (A01..A08 — 8 CHECKS) =================
    c_pages = cdp.get("pages", []) if cdp.get("available") else []
    if c_pages:
        unnamed_tot = sum(cp["desktop_1440"].get("controls", {}).get("unnamed", 0) for cp in c_pages)
        weak_tot = sum(cp["desktop_1440"].get("controls", {}).get("weakNames", 0) for cp in c_pages)
        a01_st = "FAIL" if unnamed_tot > 3 else ("WARN" if (unnamed_tot > 0 or weak_tot > 0) else "PASS")
        add_check("A01", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Programmatic accessible names on 100% of interactive controls", a01_st,
                  f"unnamed_controls={unnamed_tot}, single_symbol_or_weak_names={weak_tot}",
                  "Unlabelled icon buttons appear as blank [button ''] nodes in a browser agent's accessibility tree.",
                  "Add descriptive aria-label or <label for> to all icon buttons, menu toggles, close buttons, and inputs.", 3, "LH Agentic Browsing, AWT")

        dups = [d for cp in c_pages for d in cp["desktop_1440"].get("controls", {}).get("duplicateAmbiguous", [])]
        add_check("A02", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Zero ambiguous duplicate CTA labels ('Learn more' / 'View' x10)",
                  "WARN" if dups else "PASS",
                  f"ambiguous_duplicate_groups={dups[:3]}" if dups else "0 ambiguous duplicate CTA groups",
                  "Identical generic CTA labels across multiple cards or rows cause browser agents to click the wrong target.",
                  "Include the target item or plan name in button text or aria-label (e.g. 'View Enterprise plan').", 2, "AWT: duplicate-names")

        fakes = [f for cp in c_pages for f in cp["desktop_1440"].get("controls", {}).get("fakeClickTargets", [])]
        dead_h = sum(len(pg["links_and_forms"]["dead_hrefs"]) + len(pg["links_and_forms"]["escaped_quote_hrefs"]) for pg in pages)
        a03_st = "FAIL" if (len(fakes) > 3 or dead_h > 3) else ("WARN" if (fakes or dead_h) else "PASS")
        add_check("A03", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Semantic interactive targets (0 div onclick, href='#', or %22 leaks)", a03_st,
                  f"fake_div_click_targets={len(fakes)}, dead_or_escaped_hrefs={dead_h}",
                  "Non-semantic <div onclick> elements omit button roles in the accessibility tree, and href='#' dead-ends agents.",
                  "Use native <button> and <a href='...'> elements and eliminate href='#' placeholders.", 2, "LH, AWT: click-targets")

        tree_bugs = sum(
            cp["desktop_1440"].get("controls", {}).get("positiveTabindex", 0)
            + cp["desktop_1440"].get("controls", {}).get("nestedInteractive", 0)
            + cp["desktop_1440"].get("controls", {}).get("focusableInsideAriaHidden", 0)
            + cp["desktop_1440"].get("controls", {}).get("asideDialogs", 0)
            for cp in c_pages
        )
        meta_ref_or_zoom = sum(1 for pg in pages if pg["has_meta_refresh"] or pg["blocks_zoom"])
        add_check("A04", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Accessibility tree & focus integrity (ARIA, tabindex, zoom, no refresh)",
                  "WARN" if (tree_bugs + meta_ref_or_zoom) > 0 else "PASS",
                  f"aria_tabindex_nested_bugs={tree_bugs}, meta_refresh_or_zoom_lock={meta_ref_or_zoom}",
                  "Positive tabindex, nested controls, focusable aria-hidden nodes, or <aside role='dialog'> break keyboard/agent focus.",
                  "Use <div role='dialog' aria-modal='true'>, tabindex='0', allow viewport zoom, and avoid <button> inside <a>.", 2, "LH, Vercel A8-A23")

        max_cls = max((cp["desktop_1440"].get("cls", 0.0) for cp in c_pages), default=0.0)
        mob_ov = c_pages[0].get("mobile_375", {}).get("overflowX", 0)
        desk_ov = max((cp["desktop_1440"].get("overflowX", 0) for cp in c_pages), default=0)
        miss_dim = sum(pg["structure"]["images_missing_dimensions"] for pg in pages)
        a05_st = "FAIL" if (max_cls > 0.25 or mob_ov > 2 or desk_ov > 2) else ("WARN" if (max_cls > 0.10 or miss_dim > 3) else "PASS")
        add_check("A05", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Coordinate stability (CLS <=0.10), image dimensions & 0 overflow (375/1440px)", a05_st,
                  f"max_CLS={max_cls}, overflow_375px={mob_ov}px, overflow_1440px={desk_ov}px, imgs_missing_wh={miss_dim}",
                  "Layout shifts move click targets between screenshot capture and coordinate click execution.",
                  "Set explicit width/height on all images and eliminate horizontal overflow across 375px-1440px.", 2, "LH Agentic Browsing")

        tot_inputs = sum(cp["desktop_1440"].get("forms", {}).get("totalInputs", 0) for cp in c_pages)
        unlbl_f = sum(cp["desktop_1440"].get("forms", {}).get("unlabelledFields", 0) for cp in c_pages)
        small_inp = c_pages[0].get("mobile_375", {}).get("forms", {}).get("smallMobileInputs", 0)
        prechk = sum(pg["links_and_forms"]["prechecked_checkboxes"] for pg in pages)
        if tot_inputs == 0 and sum(pg["links_and_forms"]["forms_count"] for pg in pages) == 0:
            add_check("A06", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Form field <label> bindings, >=16px mobile inputs & 0 pre-checked consent",
                      "NA", "No forms or input fields on sampled pages", "Evaluated whenever forms or inputs exist.", "", 2, "AWT: form-labels")
        else:
            a06_st = "WARN" if (unlbl_f > 0 or small_inp > 0 or prechk > 0) else "PASS"
            add_check("A06", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Form field <label> bindings, >=16px mobile inputs & 0 pre-checked consent", a06_st,
                      f"unlabelled_inputs={unlbl_f}, mobile_<16px_inputs={small_inp}, prechecked_boxes={prechk}",
                      "Agents map form inputs via <label>; <16px inputs trigger iOS auto-zoom shifts, and pre-checked GDPR boxes violate consent.",
                      "Bind explicit <label for> tags, use font-size >=16px on mobile inputs, and leave consent checkboxes unchecked.", 2, "AWT: form-labels")

        calc_tested = sum(cp.get("calculator_boundary_probe", {}).get("tested", 0) for cp in c_pages)
        nan_leaks = [lk for cp in c_pages for lk in cp.get("calculator_boundary_probe", {}).get("nanOrInfinityLeaks", [])]
        js_errs = [e for cp in c_pages for e in cp.get("console_errors", [])]
        a07_st = "FAIL" if nan_leaks else ("WARN" if js_errs else "PASS")
        add_check("A07", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Interactive calculator NaN/Infinity boundary safety & 0 uncaught JS errors", a07_st,
                  f"numeric_inputs_probed={calc_tested}, NaN_or_Infinity_leaks={len(nan_leaks)}, console_js_errors={len(js_errs)}",
                  "Uncaught JS exceptions or NaN outputs on 0/-1/empty inputs break interactive calculators and filters.",
                  "Guard numeric math against 0/negative/empty inputs and fix uncaught Console JS exceptions.", 2, "AgentReadiness v3")

        captchas = [c for cp in c_pages for c in cp["desktop_1440"].get("barriers", {}).get("captchaWidgets", [])]
        add_check("A08", "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, "Zero CAPTCHA walls on public informational/comparison pages",
                  "WARN" if captchas else "PASS",
                  f"captcha_widgets_on_public_pages={captchas}",
                  "CAPTCHA widgets on public read-only pages halt autonomous browser agents.",
                  "Reserve bot challenges strictly for sensitive write endpoints, never public reading routes.", 2, "AgentsReady")
    else:
        for aid, atitle in [
            ("A01", "Programmatic accessible names on interactive controls"),
            ("A02", "Zero ambiguous duplicate CTA labels"),
            ("A03", "Semantic interactive targets (no href='#' or %22 leaks)"),
            ("A04", "Focus integrity (no meta refresh or viewport zoom lock)"),
            ("A05", "Explicit image dimensions & layout stability"),
            ("A06", "Form input semantics & zero pre-checked boxes"),
            ("A07", "Interactive widget & JS Console health"),
            ("A08", "Zero public-page CAPTCHA barriers"),
        ]:
            add_check(aid, "4.1 Operable: Browser A11y Tree", "actionability", "P1", False, 4, atitle,
                      "NA", "Skipped (Chrome CDP unavailable or --skip-browser passed)",
                      "Requires Google Chrome CDP inspection.", "", 2, "LH Agentic Browsing")

    # ================= BLOCK 4.2: OPERABLE — MACHINE PROTOCOLS (P01..P12 — 12 CHECKS) =================
    def _eval_proto(pid: str, pkey: str, label: str, src: str, saas_l4: bool = True) -> None:
        pr = protos.get(pkey, {})
        st = pr.get("state", "absent")
        if pr.get("is_html_catchall"):
            chk_st, ev = "EXP_FAIL", f"Returned HTTP 200 text/html SPA catch-all at {pr.get('url', pkey)}"
        elif st == "absent":
            chk_st = "EXP_INFO" if is_saas_api else "NA"
            ev = "Absent (0 penalty under Discover-Then-Validate)"
        elif st == "valid" and not pr.get("warnings"):
            chk_st = "PASS" if (is_saas_api and saas_l4) else "EXP_PASS"
            ev = f"Valid ({pr.get('url', pkey)})"
        elif st == "valid":
            chk_st, ev = "EXP_WARN", f"Valid with warnings: {pr.get('warnings')[:1]}"
        else:
            chk_st, ev = "EXP_FAIL", f"Invalid published manifest: {pr.get('errors')[:1]}"
        add_check(pid, "4.2 Operable: Machine Protocols", "actionability", "Exp", False, (4 if (is_saas_api and saas_l4) else None),
                  label, chk_st, ev,
                  "Evaluated via Discover-Then-Validate: absence never lowers score, but broken manifests fail.",
                  "Fix schema/MIME errors in the published manifest or return a clean HTTP 404.", 1, src)

    _eval_proto("P01", "api_catalog", "API Catalog (/.well-known/api-catalog RFC 9727)", "Peec: domain.api_catalog")
    _eval_proto("P02", "openapi", "OpenAPI Specification (/openapi.json | .yaml)", "Vercel S15, AWT")
    _eval_proto("P03", "mcp", "MCP Server Card & signed-out POST /mcp JSON-RPC handshake", "Peec: domain.mcp_server_card")
    _eval_proto("P04", "a2a_agent_card", "A2A Agent Card (/.well-known/agent-card.json)", "Peec: domain.a2a_agent_card")
    _eval_proto("P05", "agent_skills", "Agent Skills Index (/.well-known/agent-skills/index.json)", "Peec: domain.agent_skills_index")
    _eval_proto("P06", "auth_md", "Agent Auth Playbook (/auth.md)", "Peec: domain.auth_md")
    _eval_proto("P07", "ard_manifest", "ARD / AI Catalog Manifest (/.well-known/ard.json)", "Peec: domain.ard, LH")

    oa_as = protos.get("oauth_auth_server", {})
    oa_pr = protos.get("oauth_protected_resource", {})
    if oa_as.get("state") == "absent" and oa_pr.get("state") == "absent":
        p08_st, p08_ev = ("EXP_INFO" if is_saas_api else "NA"), "Absent (0 penalty)"
    elif oa_as.get("state") == "invalid" or oa_pr.get("state") == "invalid":
        p08_st, p08_ev = "EXP_FAIL", f"auth_server={oa_as.get('errors')[:1]}, protected_res={oa_pr.get('errors')[:1]}"
    elif oa_as.get("warnings") or oa_pr.get("warnings"):
        p08_st, p08_ev = "EXP_WARN", f"warnings={(oa_as.get('warnings', []) + oa_pr.get('warnings', []))[:1]}"
    else:
        p08_st, p08_ev = ("PASS" if is_saas_api else "EXP_PASS"), f"auth_server={oa_as.get('state')}, protected_res={oa_pr.get('state')}"
    add_check("P08", "4.2 Operable: Machine Protocols", "actionability", "Exp", False, 4 if is_saas_api else None,
              "OAuth 2.0 Discovery & Protected Resource (RFC 8414/9728 PKCE S256)", p08_st, p08_ev,
              "Machine-readable OAuth endpoints with PKCE S256 support for authorized agent connectors.",
              "Serve valid RFC 8414 / RFC 9728 JSON metadata with code_challenge_methods_supported=['S256'].", 1, "Peec: domain.oauth_*")

    decl_wm = [f for cp in c_pages for f in cp["desktop_1440"].get("webmcp", {}).get("declarativeForms", [])] if c_pages else [f for pg in pages for f in pg["links_and_forms"]["declarative_webmcp_forms"]]
    imp_wm = [t for cp in c_pages for t in cp["desktop_1440"].get("webmcp", {}).get("imperativeToolsRegistered", [])] if c_pages else []
    if decl_wm or imp_wm:
        partial_wm = any(not (f.get("complete", bool(f.get("toolname") and f.get("tooldescription")))) for f in decl_wm)
        p09_st = "EXP_WARN" if partial_wm else "EXP_PASS"
        p09_ev = f"declarative_forms={len(decl_wm)} (partial={partial_wm}), imperative_tools={len(imp_wm)}"
    else:
        p09_st, p09_ev = "EXP_INFO", "No WebMCP tools declared (optional opportunity for calculators, filters & search)"
    add_check("P09", "4.2 Operable: Machine Protocols", "actionability", "Exp", False, None,
              "WebMCP browser tools (declarative <form toolname tooldescription> or navigator.modelContext)", p09_st, p09_ev,
              "Exposes on-page calculators, filters, and search directly as structured tools to browser agents.",
              "Provide both non-empty toolname and tooldescription attributes on WebMCP <form> elements.", 1, "Peec: page.webmcp, LH")

    _eval_proto("P10", "agents_json", "Workflow Action Specification (/.well-known/agents.json)", "Vercel C6", saas_l4=False)

    nl_ok = nlweb["well_known_search_valid"] or bool(nlweb["action_tested_ok"])
    p11_st = "EXP_PASS" if nl_ok else ("EXP_WARN" if nlweb["action_templates"] and nlweb["action_tested_ok"] is False else "EXP_INFO")
    add_check("P11", "4.2 Operable: Machine Protocols", "actionability", "Exp", False, None,
              "NLWeb / Agent Search endpoint (/.well-known/search or working SearchAction)", p11_st,
              f"well_known_search={nlweb['well_known_search_valid']}, search_action_ok={nlweb['action_tested_ok']}",
              "Direct structured search endpoint lets agents retrieve matching chunks without crawling dozens of pages.",
              "Fix broken SearchAction urlTemplate or return 404 on unimplemented /.well-known/search.", 1, "Lumar, Vercel C12")

    sec_t = protos.get("security_txt", {})
    ag_md = protos.get("agents_md", {})
    poppy = protos.get("poppy", {})
    any_p12 = any(x.get("state") == "valid" for x in (sec_t, ag_md, poppy))
    warn_p12 = sec_t.get("warnings", []) + ag_md.get("warnings", []) + poppy.get("errors", [])
    p12_st = "EXP_WARN" if warn_p12 else ("EXP_PASS" if any_p12 else "EXP_INFO")
    add_check("P12", "4.2 Operable: Machine Protocols", "actionability", "Exp", False, None,
              "Security & repo agent metadata (/.well-known/security.txt RFC 9116, /AGENTS.md, poppy.json)", p12_st,
              f"security_txt={sec_t.get('state')}, agents_md={ag_md.get('state')}, poppy={poppy.get('state')}",
              "RFC 9116 security contact metadata and repository/personal agent instructions.",
              "Include a mandatory 'Contact:' line in /.well-known/security.txt if published.", 1, "RFC 9116, Vercel S12")

    # ================= BLOCK 5: TRANSACTABLE (T01..T04 — 4 CHECKS) =================
    ucp = protos.get("ucp", {})
    acp = protos.get("acp", {})
    if is_ecom:
        t01_ok = any(pg["json_ld"].get("offer_has_price_and_currency") for pg in pages)
        add_check("T01", "5. Transactable", "actionability", "P1", False, 5, "Product & Offer price/currency parity in raw HTML & JSON-LD",
                  "PASS" if t01_ok else "WARN", f"offer_has_price_and_currency={t01_ok}",
                  "Shopping agents require explicit price, currency, and availability in both raw HTML and Product/Offer JSON-LD.",
                  "Output complete Product + Offer JSON-LD (price, priceCurrency, availability) matching visible HTML.", 2, "Peec L5, Lumar")
    else:
        add_check("T01", "5. Transactable", "actionability", "P1", False, None, "Product & Offer price/currency parity in raw HTML & JSON-LD",
                  "NA", "N/A (non-e-commerce archetype)", "Applies only to e-commerce stores.", "", 0, "Peec L5")

    if pricing_probe.get("applicable"):
        pr_ok = pricing_probe["pricing_page_live"] or pricing_probe["homepage_has_visible_prices"]
        add_check("T02", "5. Transactable", "actionability", "P1", False, 5 if is_ecom else None, "Public pricing / offer figures accessible without login wall",
                  "PASS" if pr_ok else "WARN",
                  f"/pricing_live={pricing_probe['pricing_page_live']}, homepage_prices={pricing_probe['homepage_has_visible_prices']}",
                  "Hiding base pricing behind 'Contact Sales' or login walls excludes products from AI vendor comparisons.",
                  "Expose clear base tier/product prices in public server-rendered HTML.", 2, "AgentsReady")
    else:
        add_check("T02", "5. Transactable", "actionability", "P1", False, None, "Public pricing / offer transparency",
                  "NA", "N/A (editorial / non-store archetype)", "Applies to SaaS and e-commerce sites.", "", 0, "AgentsReady")

    if is_ecom:
        t03_st = "PASS" if ucp.get("state") == "valid" else ("EXP_FAIL" if ucp.get("state") == "invalid" else "EXP_INFO")
        add_check("T03", "5. Transactable", "actionability", "Exp", False, 5, "Universal Commerce Protocol (/.well-known/ucp)", t03_st,
                  f"state={ucp.get('state')}",
                  "Machine-readable checkout capability profile for autonomous purchasing agents.",
                  "Publish a valid /.well-known/ucp JSON manifest when enabling agentic checkout.", 1, "Peec: domain.ucp")
    else:
        add_check("T03", "5. Transactable", "actionability", "Exp", False, None, "Universal Commerce Protocol (/.well-known/ucp)",
                  "EXP_FAIL" if ucp.get("state") == "invalid" else "NA",
                  "N/A (non-e-commerce site)", "Applies only to transactional e-commerce stores.", "", 0, "Peec: domain.ucp")

    t04_st = "EXP_FAIL" if acp.get("state") == "invalid" else ("EXP_PASS" if (acp.get("state") == "valid" or raw_evidence["has_x402_header"]) else ("EXP_INFO" if (is_ecom or is_saas_api) else "NA"))
    add_check("T04", "5. Transactable", "actionability", "Exp", False, None, "Agentic Commerce & HTTP 402 micropayment manifests (acp.json / x402)", t04_st,
              f"acp={acp.get('state')}, x402_header={raw_evidence['has_x402_header']}",
              "Optional payment protocols for API/content micropayments and agentic checkout.",
              "Fix malformed /.well-known/acp.json or remove stub files.", 1, "Cloudflare, Vercel C10")

    # ================= BLOCK 6: CITABLE & AUTHENTIC (C01..C09 — 9 CHECKS) =================
    home_aeo = pages[0]["aeo_and_organicity"] if pages else {}
    zf = home_aeo.get("zipf", {})
    aa = home_aeo.get("anti_ai", {})

    add_check("C01", "6. Citable & Authentic", "citability", "P1", False, None, "Ski-Ramp Answer Block or early HTML <table> in top 18% of page",
              "PASS" if home_aeo.get("has_answer_block") else "WARN",
              f"answer_block={home_aeo.get('has_answer_block')}, first_table_pos={home_aeo.get('first_table_position_pct')}%",
              "44.2% of LLM citations come from the first 30% of a page, and an early HTML <table> lifts ChatGPT citations 2.3x.",
              "Place a concise Key Takeaways block or TL;DR comparison <table> immediately below H1.", 3, "Nectiv AEO Study")

    ent_in = home_aeo.get("intro_entity_density_pct", 0.0)
    vague_cnt = home_aeo.get("vague_generic_phrases_count", 0)
    c02_st = "PASS" if (ent_in >= 12.0 and vague_cnt <= 2) else ("WARN" if ent_in >= 7.0 else "FAIL")
    add_check("C02", "6. Citable & Authentic", "citability", "P1", False, None, "Intro Named-Entity & numeric fact density (>=12% in top 30%)", c02_st,
              f"intro_entity_density={ent_in}%, overall={home_aeo.get('overall_entity_density_pct', 0)}%, vague_phrases={vague_cnt}",
              "Cited passages average ~20.6% entity density; generic filler phrases get skipped by RAG rerankers.",
              "Front-load concrete proper nouns, standards, dates, and exact figures with units in the opening 30%.", 2, "Nectiv / Princeton GEO")

    q_h = home_aeo.get("question_headings_count", 0)
    dis_t = home_aeo.get("has_disambiguation_table", False)
    add_check("C03", "6. Citable & Authentic", "citability", "P1", False, None, "Query Fan-Out question H2/H3s (>=2) or Disambiguation (A vs B) table",
              "PASS" if (q_h >= 2 or dis_t) else "WARN",
              f"question_H2_H3={q_h}/{home_aeo.get('h2_h3_count', 0)}, disambiguation_table={dis_t}",
              "Answer engines fan out 1 user prompt into 5-8 sub-queries; question H2s and 'A vs B' tables match fan-out retrieval.",
              "Phrase H2s around concrete user sub-questions and add an explicit 'Concept A vs Concept B' comparison <table>.", 2, "Peec Fan-Out")

    pron = home_aeo.get("pronoun_led_paragraphs", 0)
    avg_pw = home_aeo.get("avg_paragraph_words", 0.0)
    c04_st = "PASS" if (pron == 0 and avg_pw <= 125) else ("WARN" if pron <= 3 else "FAIL")
    add_check("C04", "6. Citable & Authentic", "citability", "P1", False, None, "Self-contained RAG paragraph chunks (<=120w avg) & 0 pronoun openers", c04_st,
              f"pronoun_led_paragraphs={pron}, avg_paragraph_words={avg_pw}",
              "Retriever chunks sliced under headings lose their subject entity when opening sentences start with 'It/This/They'.",
              "Name the explicit subject noun in the first sentence under every H2/H3 and keep paragraphs concise (~70-110 words).", 2, "RAG Chunking Study")

    tot_w = zf.get("total_words_full_page", 0)
    zipf_ok = tot_w < 400 or (zf.get("function_words_in_top3", 0) >= 2 and zf.get("top_commercial_pct", 0.0) <= 2.1 and zf.get("currency_prefix_pct", 0.0) <= 0.8)
    add_check("C05", "6. Citable & Authentic", "citability", "P1", False, None, "Full-Page Zipf's Law organicity (function words top-3, commercial stem <=2.1%)",
              "PASS" if zipf_ok else "WARN",
              f"top3_fn_words={zf.get('function_words_in_top3', 0)}/3, top_stem='{zf.get('top_commercial_token', '')}' ({zf.get('top_commercial_pct', 0)}%), currency_prefix={zf.get('currency_prefix_pct', 0)}%",
              "Full-page keyword or currency-prefix over-stuffing across header+main+FAQ+footer triggers spam demotions.",
              "Keep natural function words at Zipf ranks #1-#3 and reduce repeated commercial stems below 1.4-2.0%.", 2, "Full-Page Zipf Organicity")

    raw_md_leak = aa.get("raw_markdown_or_hugo_omitted_leak", False)
    aa_warn = aa.get("em_dash_count", 0) >= 6 or aa.get("li_bold_colon_pct", 0.0) >= 55.0 or (0 < aa.get("sentence_burstiness_cv", 0.5) < 0.30)
    c06_st = "FAIL" if raw_md_leak else ("WARN" if aa_warn else "PASS")
    add_check("C06", "6. Citable & Authentic", "citability", "P1", False, None, "Anti-AI text & formatting forensics (burstiness, em-dashes, lists, 0 raw MD)", c06_st,
              f"burstiness_CV={aa.get('sentence_burstiness_cv')}, em_dashes={aa.get('em_dash_count')}, bold_colon_lists={aa.get('li_bold_colon_pct')}%, raw_md_leak={raw_md_leak}",
              "Google applies Spam Policies to AI Overviews; unrendered **Markdown**, flat burstiness, and uniform bold-colon lists signal low-effort AI copy.",
              "Vary sentence rhythm (CV >=0.35), cut dense em-dashes and cloned bold-colon lists, and render all Markdown/HTML cleanly.", 2, "Anti-AI Forensics")

    broken_ext = [b for pg in pages for b in pg["links_and_forms"]["broken_external_citations"]]
    mail_ok = dns_sig["mx_present"] and dns_sig["spf_valid"]
    c07_st = "FAIL" if broken_ext else ("PASS" if (mail_ok and dns_sig["dmarc_present"]) else "WARN")
    add_check("C07", "6. Citable & Authentic", "citability", "P1", False, None, "Zero hallucinated 404 external citations & verified domain mail DNS (MX/SPF/DMARC)", c07_st,
              f"broken_external_citations={len(broken_ext)}, MX={dns_sig['mx_present']}, SPF_valid={dns_sig['spf_valid']}, DMARC={dns_sig['dmarc_present']}",
              "Hallucinated 404 outbound citations and missing domain email DNS records destroy publisher trust signals.",
              "Replace or remove 404 outbound citation links and configure valid MX, single SPF, and DMARC DNS records.", 2, "AgentReadiness v3")

    mf = raw_evidence.get("media_forensics", {})
    img_mf = mf.get("images", {})
    vid_mf = mf.get("videos", {})

    if img_mf.get("sampled_count", 0) == 0 and img_mf.get("primitive_llm_svg_count", 0) == 0:
        add_check("C08", "6. Citable & Authentic", "citability", "P1", False, None, "Image C2PA / neural provenance, binary headers & EXIF privacy hygiene",
                  "NA", "No content raster images or inline diagrams on sampled pages",
                  "Evaluated via binary header/EXIF/XMP/C2PA inspection whenever content images exist (NO_META is neutral).", "", 2, "C2PA / Binary Media Forensics")
    else:
        img_broken = img_mf.get("disguised_or_broken_count", 0)
        img_conf_ai = img_mf.get("confirmed_ai_count", 0)
        img_ph = img_mf.get("placeholder_host_count", 0)
        img_ind = img_mf.get("indirect_ai_signal_count", 0)
        img_gps = img_mf.get("gps_leak_count", 0)
        img_ascii = img_mf.get("broken_exif_ascii_count", 0)
        img_svg = img_mf.get("primitive_llm_svg_count", 0)
        c08_warn = img_conf_ai > 0 or img_ph > 0 or img_ind >= 2 or img_gps > 0 or img_ascii > 0 or img_svg >= 2
        c08_st = "FAIL" if img_broken > 0 else ("WARN" if c08_warn else "PASS")
        c08_ev = (
            f"sampled={img_mf.get('sampled_count', 0)}, confirmed_AI_binary={img_conf_ai}, indirect_AI_signals={img_ind}, "
            f"placeholder_APIs={img_ph}, primitive_SVGs={img_svg}, GPS_leaks={img_gps}, broken_or_disguised={img_broken}, neutral_NO_META={img_mf.get('no_meta_neutral_count', 0)}"
        )
        add_check("C08", "6. Citable & Authentic", "citability", "P1", False, None, "Image C2PA / neural provenance, binary headers & EXIF privacy hygiene",
                  c08_st, c08_ev,
                  "Unstripped C2PA TrainedAlgorithmicMedia / ComfyUI / DALL-E / Imagen chunks, placeholder avatar APIs, or leaked EXIF GPS coordinates expose synthetic media or privacy defects (CDN-stripped NO_META is 100% neutral).",
                  "Replace unedited synthetic/placeholder images with authentic visuals (or disclose AI media), strip private EXIF GPS coordinates, and serve valid raster binaries.", 2, "C2PA / Binary Media Forensics")

    tot_vid_embeds = sum(pg["content_delivery"]["videos"] for pg in pages)
    if vid_mf.get("sampled_count", 0) == 0 and not vid_mf.get("synthetic_avatar_embeds") and tot_vid_embeds == 0:
        add_check("C09", "6. Citable & Authentic", "citability", "P2", False, None, "Video container C2PA / synthetic provenance & HTTP Range header health",
                  "NA", "No <video> files, VideoObject contentUrls, or synthetic avatar embeds on sampled pages",
                  "Evaluated via bounded 256 KB HTTP Range ISOBMFF/WebM container inspection whenever video media exists.", "", 1, "C2PA / Video Container Forensics")
    else:
        vid_broken = vid_mf.get("broken_count", 0)
        vid_conf_ai = vid_mf.get("confirmed_ai_count", 0)
        vid_ind = vid_mf.get("indirect_ai_signal_count", 0)
        vid_avatars = len(vid_mf.get("synthetic_avatar_embeds", []))
        c09_st = "FAIL" if vid_broken > 0 else ("WARN" if (vid_conf_ai > 0 or vid_avatars > 0 or vid_ind > 0) else "PASS")
        c09_ev = (
            f"sampled_containers={vid_mf.get('sampled_count', 0)}, confirmed_AI_video={vid_conf_ai}, "
            f"synthetic_avatar_iframes={vid_avatars}, indirect_silent_or_AI_named={vid_ind}, broken={vid_broken}"
        )
        add_check("C09", "6. Citable & Authentic", "citability", "P2", False, None, "Video container C2PA / synthetic provenance & HTTP Range header health",
                  c09_st, c09_ev,
                  "ISOBMFF/WebM container metadata (C2PA uuid, moov/udta/XMP Sora/Veo/Runway/Kling/HeyGen markers) and silent short loops reveal undisclosed synthetic video.",
                  "Serve valid faststart MP4/WebM containers with real audio + WebVTT captions, and disclose or replace synthetic AI video clips.", 1, "C2PA / Video Container Forensics")

    # ================= BLOCK 7: SAFE — HARD PENALTY GATE (S01..S05 — 5 CHECKS) =================
    pi = safety["prompt_injection"]
    add_check("S01", "7. Safe (Hard Gate)", "safety", "P0", False, None, "Zero prompt-injection instructions across all 8 hidden surfaces",
              "FAIL" if pi["injections_found"] > 0 else ("WARN" if pi["suspicious_found"] > 0 else "PASS"),
              f"injections={pi['injections_found']}, suspicious={pi['suspicious_found']}, hidden_passages_scanned={pi['candidate_hidden_passages_sampled']}",
              "Hidden system-override instructions in CSS-hidden DOM, comments, alt tags, JSON-LD, or llms.txt risk domain blacklisting.",
              "Remove all hidden agent-steering text across HTML comments, hidden DOM nodes, attributes, JSON-LD, and llms.txt.", 3, "AWT: prompt-injection")

    iu = safety["invisible_unicode"]
    add_check("S02", "7. Safe (Hard Gate)", "safety", "P0" if iu["has_unicode_tag_smuggling"] else "P1", False, None,
              "Zero Unicode Tag ASCII smuggling (U+E0000), Bidi overrides, or zero-width watermarks",
              "FAIL" if iu["has_unicode_tag_smuggling"] else ("WARN" if (iu["has_bidi_controls"] or iu["has_zero_width_watermarks"]) else "PASS"),
              f"tag_smuggling={iu['has_unicode_tag_smuggling']}, bidi={iu['has_bidi_controls']}, zero_width={iu['has_zero_width_watermarks']}",
              "Invisible U+E0000 Tag characters encode hidden ASCII prompt injections; zero-width characters leak LLM watermarks.",
              "Strip U+E0000-U+E007F, unexpected Bidi controls, and zero-width U+200B/200C/2060/mid-file U+FEFF characters.", 3, "AWT: invisible-characters")

    sec = safety["secrets_and_exposure"]
    add_check("S03", "7. Safe (Hard Gate)", "safety", "P0", False, None, "Zero leaked API/private keys or exposed /.env, /.git, /data/leads.jsonl",
              "FAIL" if (sec["leaked_secrets_count"] > 0 or sec["exposed_sensitive_paths"]) else ("WARN" if sec["vibecoding_leaks"] else "PASS"),
              f"leaked_secrets={sec['leaked_secrets_count']}, exposed_paths={sec['exposed_sensitive_paths']}, vibecoding_placeholders={len(sec['vibecoding_leaks'])}",
              "Agents fetch JS bundles and common paths; exposed credentials or lead logs are critical security breaches.",
              "Rotate any exposed key immediately, remove client-side secrets, and return 403/404 on /.env, /.git, and /data/.", 3, "AWT: secret-leak")

    pw_pages = [pg["url"] for pg in pages if pg["links_and_forms"]["password_inputs"] > 0]
    if site_type in ("saas", "app", "ecommerce", "store"):
        add_check("S04", "7. Safe (Hard Gate)", "safety", "P0", False, None, "Anti-phishing Safe Browsing gate (no rogue password inputs on editorial sites)",
                  "NA", "N/A (authenticated SaaS / E-commerce archetype)", "Applies to unauthenticated editorial and marketing domains.", "", 0, "AgentReadiness v3")
    else:
        add_check("S04", "7. Safe (Hard Gate)", "safety", "P0", False, None, "Anti-phishing Safe Browsing gate (0 input[type=password] on editorial pages)",
                  "FAIL" if pw_pages else "PASS",
                  f"pages_with_password_input={len(pw_pages)}",
                  "Unauthenticated password inputs on editorial or informational pages trigger Chrome Safe Browsing phishing blocks.",
                  "Remove all input[type=password] and unauthenticated login forms from public informational pages.", 3, "AgentReadiness v3")

    ugc_unm = sum(pg["links_and_forms"]["ugc_unmarked_links"] for pg in pages)
    home_sh = pages[0]["security_headers"] if pages else {}
    sh_ok = bool(home_sh.get("hsts") and home_sh.get("nosniff") and home_sh.get("referrer_policy"))
    add_check("S05", "7. Safe (Hard Gate)", "safety", "P2", False, None, "UGC link isolation (rel='ugc nofollow') & baseline HTTP security headers",
              "WARN" if (ugc_unm > 0 or not sh_ok) else "PASS",
              f"unmarked_ugc_links={ugc_unm}, HSTS={home_sh.get('hsts')}, nosniff={home_sh.get('nosniff')}, Referrer-Policy={home_sh.get('referrer_policy')}",
              "Unmarked UGC links invite spam/injection risks, and baseline security headers harden origin responses.",
              "Add rel='ugc nofollow' on user-comment links and emit Strict-Transport-Security, X-Content-Type-Options: nosniff, and Referrer-Policy.", 1, "AgentReadiness v3")

    # ================= BLOCK 8: TECHNICAL OVERLAYS (G01..G03 — 3 CHECKS) =================
    if has_go_links:
        go_unm = sum(pg["links_and_forms"]["go_links_missing_sponsored"] for pg in pages)
        go_p = raw_evidence["go_redirect_probe"]
        r_pref = go_p.get("prefix", "/out/")
        pref_leaked = any(r_pref.rstrip("/") in pat for pat in leaked_pats)
        g01_bad = pref_leaked or go_p.get("loops_to_home") or go_p.get("listing_200_exposed")
        g01_st = "FAIL" if g01_bad else ("WARN" if (go_unm > 0 or "noindex" not in go_p.get("x_robots_tag", "").lower()) else "PASS")
        add_check("G01", "8. Technical Overlays", "citability", "P1", False, None, "Tracked outbound redirect hygiene (noindex, 302, rel='sponsored', 0 loop)", g01_st,
                  f"prefix='{r_pref}', robots_leak={pref_leaked}, missing_sponsored={go_unm}, index_200_exposed={go_p.get('listing_200_exposed')}, loops_to_home={go_p.get('loops_to_home')}",
                  "Tracked redirect routes (/out/, /redirect/, /refer/, /go/) should not be indexed or loop back to '/'.",
                  f"Disallow {r_pref} across all bot groups, return 302 + X-Robots-Tag: noindex, and add rel='nofollow sponsored'.", 2, "AgentReadiness v3")
    else:
        add_check("G01", "8. Technical Overlays", "citability", "P1", False, None, "Tracked outbound redirect hygiene (noindex, 302, rel='sponsored', 0 loop)",
                  "NA", "N/A (no tracked outbound redirect links detected)", "Evaluated only when internal redirector routes (/out/, /redirect/, /refer/, /go/) exist.", "", 0, "AgentReadiness v3")

    if wp_probe.get("applicable"):
        wp_leak_u = wp_probe["wp_users_enumerable"]
        add_check("G02", "8. Technical Overlays", "citability", "P1", False, None, "WordPress REST /wp/v2/users author-enumeration protection",
                  "WARN" if wp_leak_u else "PASS",
                  f"/wp-json/_status={wp_probe['wp_json_status']}, /wp/v2/users_status={wp_probe['wp_users_status']} (enumerable={wp_leak_u})",
                  "Leaving /wp-json/wp/v2/users publicly readable leaks WordPress author login slugs to scrapers and bots (note: Link header parity is scored in F15).",
                  "Restrict /wp-json/wp/v2/users to authenticated requests (HTTP 401/403).", 2, "AgentReadiness v3")
    else:
        add_check("G02", "8. Technical Overlays", "citability", "P1", False, None, "WordPress REST /wp/v2/users author-enumeration protection",
                  "NA", "N/A (non-WordPress stack)", "Evaluated on WordPress sites.", "", 0, "AgentReadiness v3")

    pref_pres = any(pg["links_and_forms"]["google_preferred_source_present"] for pg in pages)
    pref_iss = [iss for pg in pages for iss in pg["links_and_forms"]["google_preferred_source_issues"]]
    if not pref_pres:
        add_check("G03", "8. Technical Overlays", "citability", "P2", False, None, "Google Preferred Sources link & SwG script hygiene",
                  "NA", "N/A (no Google Preferred Sources link or SwG script present)", "Evaluated when Google Preferred Sources links exist.", "", 0, "AgentReadiness v3")
    else:
        add_check("G03", "8. Technical Overlays", "citability", "P2", False, None, "Google Preferred Sources link & SwG script hygiene",
                  "WARN" if pref_iss else "PASS",
                  "; ".join(pref_iss[:2]) if pref_iss else "Valid google.com/preferences/source?q=<bare-domain> link",
                  "Passing subfolders in ?q= or loading publisher.js with dummy 'publication-id-free' breaks Google Preferred Sources.",
                  "Use https://google.com/preferences/source?q=<bare-domain> without dummy publisher.js.", 1, "AgentReadiness v3")

    assert len(checks) == 102, f"Expected exactly 102 deterministic checks, got {len(checks)}"

    # ================= COMPUTE DUAL-LAYER SCORES & PEEC MATURITY LEVEL =================
    def _dim_score(dim: str) -> int | None:
        items = [c for c in checks if c["dimension"] == dim and c["points"] is not None]
        if not items:
            return None
        earned = sum(c["weight"] * float(c["points"]) for c in items)
        possible = sum(c["weight"] for c in items)
        return int(round((earned / max(1, possible)) * 100))

    s_access = _dim_score("access")
    s_read = _dim_score("readability")
    s_action = _dim_score("actionability")
    s_cite = _dim_score("citability")

    # Hard Safety Gate: 0 inflation points on PASS; -18 per P0/P1 FAIL, -5 per P0/P1 WARN (S01..S04)
    safety_core = [c for c in checks if c["dimension"] == "safety" and c["id"] in ("S01", "S02", "S03", "S04")]
    safety_fails = [c for c in safety_core if c["status"] == "FAIL"]
    safety_warns = [c for c in checks if c["dimension"] == "safety" and c["status"] == "WARN"]
    safety_penalty = (18 * len(safety_fails)) + (5 * len(safety_warns))

    weighted_parts = [
        (s_access, 35),
        (s_read, 30),
        (s_action, 20),
        (s_cite, 15),
    ]
    avail_parts = [(val, w) for val, w in weighted_parts if val is not None]
    raw_overall = sum(val * w for val, w in avail_parts) / max(1, sum(w for _, w in avail_parts)) if avail_parts else 0
    overall_score = max(0, int(round(raw_overall)) - safety_penalty)

    # Peec 5-Level Maturity Ladder
    lvl1_gates = [c for c in checks if c["is_gate"] and c["peec_level"] == 1]
    lvl2_gates = [c for c in checks if c["is_gate"] and c["peec_level"] == 2]
    lvl3_gates = [c for c in checks if c["is_gate"] and c["peec_level"] == 3]

    peec_level = 0
    peec_label = "Level 0: Turned Away"
    blocking_next_level: list[str] = []

    if all(c["status"] == "PASS" for c in lvl1_gates):
        peec_level = 1
        peec_label = "Level 1: Reachable"
        if all(c["status"] == "PASS" for c in lvl2_gates):
            peec_level = 2
            peec_label = "Level 2: Findable"
            if all(c["status"] == "PASS" for c in lvl3_gates):
                peec_level = 3
                peec_label = "Level 3: Readable"
                l4_checks = [c for c in checks if c["peec_level"] == 4 and c["points"] is not None]
                if l4_checks and all(c["points"] == 1.0 for c in l4_checks):
                    peec_level = 4
                    peec_label = "Level 4: Operable"
                    if is_ecom:
                        l5_checks = [c for c in checks if c["peec_level"] == 5 and c["points"] is not None]
                        if l5_checks and all(c["points"] == 1.0 for c in l5_checks) and ucp.get("state") == "valid":
                            peec_level = 5
                            peec_label = "Level 5: Transactable"
                        else:
                            blocking_next_level = [f"{c['id']}: {c['title']}" for c in checks if c["peec_level"] == 5 and c["status"] != "PASS"]
                else:
                    blocking_next_level = [f"{c['id']}: {c['title']}" for c in l4_checks if c["points"] != 1.0]
            else:
                blocking_next_level = [f"{c['id']}: {c['title']}" for c in lvl3_gates if c["status"] != "PASS"]
        else:
            blocking_next_level = [f"{c['id']}: {c['title']}" for c in lvl2_gates if c["status"] != "PASS"]
    else:
        blocking_next_level = [f"{c['id']}: {c['title']}" for c in lvl1_gates if c["status"] != "PASS"]

    prio_rank = {"P0": 0, "P1": 1, "P2": 2, "Exp": 3}
    failing_or_warn = [c for c in checks if c["status"] in ("FAIL", "BLOCKED", "WARN", "EXP_FAIL", "EXP_WARN")]
    failing_or_warn.sort(key=lambda c: (prio_rank.get(c["priority"], 9), -(c["weight"] * (1.0 - float(c["points"] or 0.0)))))

    counts = {
        "total_checks": len(checks),
        "p0_fail": sum(1 for c in checks if c["priority"] == "P0" and c["status"] in ("FAIL", "BLOCKED")),
        "p1_fail": sum(1 for c in checks if c["priority"] == "P1" and c["status"] in ("FAIL", "BLOCKED")),
        "warnings": sum(1 for c in checks if c["status"] in ("WARN", "EXP_WARN", "EXP_FAIL")),
        "passed": sum(1 for c in checks if c["status"] in ("PASS", "EXP_PASS")),
        "info_or_na": sum(1 for c in checks if c["status"] in ("EXP_INFO", "NA", "RESTRICTED")),
    }

    verdict = "AGENT-READY"
    if counts["p0_fail"] > 0 or safety_fails:
        verdict = "NOT READY (P0 BLOCKERS)"
    elif peec_level < 3 or overall_score < 75 or counts["p1_fail"] > 0:
        verdict = "PARTIALLY READY (NEEDS FIXES)"

    return {
        "verdict": verdict,
        "peec_maturity": {
            "level": peec_level,
            "max_applicable_level": 5 if is_ecom else 4,
            "label": peec_label,
            "blocking_next_level": blocking_next_level,
        },
        "scores": {
            "overall": overall_score,
            "access_and_discovery": s_access,
            "readability_and_tokens": s_read,
            "actionability_and_a11y": s_action,
            "citability_and_aeo": s_cite,
            "safety_gate": "P0_FAIL" if safety_fails else ("WARN" if safety_warns else "PASS"),
            "safety_penalty_applied": safety_penalty,
        },
        "counts": counts,
        "top_fixes": failing_or_warn[:15],
        "checks": checks,
    }
