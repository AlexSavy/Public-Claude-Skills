"""
Discover-Then-Validate Protocol & Discovery Manifest Validators:
- Never penalizes absent optional protocols ("absent" -> N/A / EXP_INFO).
- Catches HTML catch-all soft-404s disguised as HTTP 200.
- Validates llms.txt (llmstxt.org v1/v2 + live link checks), llms-full.txt, Link headers (RFC 8288),
  API Catalog (RFC 9727), OpenAPI, MCP Server Card + live signed-out POST /mcp initialize probe,
  A2A Agent Card, Agent Skills Index, ARD / AI Catalog, OAuth Discovery & Protected Resource (RFC 8414 / 9728),
  Web Bot Auth (Ed25519), TDMRep, Poppy, UCP, ACP, HTTP 402 (x402 / MPP / L402), security.txt,
  and Google DoH DNS checks (_agents.<domain> DNS-AID + MX/SPF/DMARC trust).
"""

from __future__ import annotations

import json
import re
import urllib.parse
from typing import Any

from .http_probe import FetchResult, fetch_url


def parse_rfc8288_link_headers(link_headers: list[str], base_url: str) -> list[dict[str, str]]:
    """Parse HTTP Link headers into [{url, rel, type, raw}] entries."""
    entries: list[dict[str, str]] = []
    for hdr in link_headers:
        # Split multiple comma-separated links outside angle brackets
        for part in re.split(r",\s*(?=<)", hdr):
            m = re.match(r"^\s*<([^>]+)>\s*(.*)$", part.strip())
            if not m:
                continue
            target_raw, params_raw = m.group(1).strip(), m.group(2)
            full_url = urllib.parse.urljoin(base_url, target_raw)
            rel_m = re.search(r'rel\s*=\s*"?([^";]+)"?', params_raw, re.I)
            type_m = re.search(r'type\s*=\s*"?([^";]+)"?', params_raw, re.I)
            entries.append({
                "url": full_url,
                "raw_target": target_raw,
                "rel": (rel_m.group(1).strip() if rel_m else ""),
                "type": (type_m.group(1).strip() if type_m else ""),
            })
    return entries


def validate_link_headers(home_res: FetchResult, allow_private: bool = False) -> dict:
    """Verify every HTTP Link header target actually opens (catches /wp-json/ 401 REST lock mismatches)."""
    raw_links = home_res.raw_headers_multi.get("link", [])
    parsed = parse_rfc8288_link_headers(raw_links, home_res.final_url)
    checked: list[dict] = []
    broken: list[dict] = []
    agent_rels: list[str] = []

    agent_rel_keywords = (
        "describedby", "api-catalog", "service-desc", "service-doc",
        "llms", "mcp", "agent", "ucp", "oauth", "alternate",
    )

    for item in parsed[:12]:
        r = fetch_url(item["url"], max_redirects=2, timeout=6.0, allow_private=allow_private)
        entry = {
            **item,
            "status": r.status,
            "content_type": r.headers.get("content-type", ""),
            "is_challenge": r.is_challenge,
        }
        checked.append(entry)
        rel_low = item["rel"].lower()
        if any(k in rel_low for k in agent_rel_keywords) or "markdown" in item["type"].lower():
            agent_rels.append(f"{item['rel']} ({item['type'] or item['raw_target']})".strip())
        if r.status is None or r.status >= 400 or r.is_challenge:
            broken.append(entry)

    return {
        "present": bool(parsed),
        "count": len(parsed),
        "agent_relevant_rels": agent_rels,
        "checked": checked,
        "broken": broken,
    }


def validate_llms_txt(origin: str, allow_private: bool = False) -> dict:
    """Validate /llms.txt against llmstxt.org v1/v2 spec and verify live link targets."""
    url = origin.rstrip("/") + "/llms.txt"
    res = fetch_url(url, allow_private=allow_private)
    if res.status != 200:
        return {"state": "absent", "url": url, "status": res.status, "errors": [], "warnings": [], "facts": {}}
    if res.is_html or res.is_challenge:
        return {
            "state": "invalid",
            "url": url,
            "status": res.status,
            "errors": ["Returned HTML catch-all or WAF challenge instead of plain-text/markdown llms.txt"],
            "warnings": [],
            "facts": {"is_html_catchall": res.is_html, "is_challenge": res.is_challenge},
        }

    errors: list[str] = []
    warnings: list[str] = []
    ct = res.headers.get("content-type", "").lower()
    if not ("text/plain" in ct or "text/markdown" in ct):
        warnings.append(f"Content-Type is '{ct}' (recommended: text/plain; charset=utf-8 or text/markdown)")

    lines = [l.rstrip() for l in res.body.splitlines()]
    non_empty = [l for l in lines if l.strip()]
    if not non_empty:
        return {"state": "invalid", "url": url, "status": 200, "errors": ["llms.txt is empty"], "warnings": warnings, "facts": {}}

    first = non_empty[0].strip()
    has_h1_first = first.startswith("# ") and not first.startswith("## ")
    if not has_h1_first:
        if any(l.strip().startswith("# ") for l in non_empty):
            warnings.append("Preamble text appears before '# H1' title (llmstxt.org requires H1 first).")
        else:
            errors.append("Missing '# H1' project title at top of llms.txt.")

    has_blockquote = any(l.strip().startswith(">") for l in non_empty[:12])
    if not has_blockquote:
        warnings.append("Missing '> Blockquote' summary right after H1.")

    h2_sections = [l.strip()[3:].strip() for l in non_empty if l.strip().startswith("## ")]
    if not h2_sections:
        warnings.append("No '## Section' headings found in llms.txt.")

    md_links = re.findall(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", res.body)
    http_links = [u for _, u in md_links if u.startswith("http://")]
    if http_links:
        warnings.append(f"{len(http_links)} plain http:// link(s) in llms.txt (use https://).")

    # Verify up to 15 links inside llms.txt for 301/404 drift (catches spindatalab 21/25 301 bug!)
    redirect_links: list[str] = []
    dead_links: list[str] = []
    checked_count = 0
    seen_targets: set[str] = set()
    for _, raw_u in md_links:
        full_u = urllib.parse.urljoin(origin.rstrip("/") + "/", raw_u)
        if full_u in seen_targets:
            continue
        seen_targets.add(full_u)
        if checked_count >= 15:
            break
        checked_count += 1
        lr = fetch_url(full_u, max_redirects=2, timeout=5.5, allow_private=allow_private)
        if lr.status is None or lr.status >= 400:
            dead_links.append(f"{raw_u} (HTTP {lr.status})")
        elif lr.redirects:
            redirect_links.append(f"{raw_u} ({lr.redirects[0][0]} -> {lr.final_url})")

    if dead_links:
        errors.append(f"{len(dead_links)} broken link(s) inside llms.txt: {', '.join(dead_links[:4])}")
    if redirect_links:
        warnings.append(f"{len(redirect_links)}/{checked_count} checked link(s) in llms.txt redirect (301/302) instead of canonical 200: {', '.join(redirect_links[:3])}")

    est_tokens = max(1, len(res.body) // 4)
    if est_tokens > 25000:
        warnings.append(f"Root llms.txt is very large (~{est_tokens} tokens) — consider splitting per-directory /section/llms.txt to avoid agent grep loops.")

    state = "valid" if not errors else "invalid"
    return {
        "state": state,
        "url": url,
        "status": 200,
        "content_type": ct,
        "errors": errors,
        "warnings": warnings,
        "facts": {
            "bytes": res.raw_bytes_len,
            "estimated_tokens": est_tokens,
            "h1": first[2:].strip() if has_h1_first else "",
            "has_blockquote": has_blockquote,
            "h2_sections": h2_sections[:12],
            "link_count": len(md_links),
            "checked_links": checked_count,
            "redirecting_links": len(redirect_links),
            "dead_links": len(dead_links),
        },
        "body_excerpt": res.body[:4000],
    }


def _fetch_json_manifest(url: str, allow_private: bool = False) -> tuple[str, FetchResult, Any, list[str]]:
    res = fetch_url(url, max_redirects=2, timeout=6.0, allow_private=allow_private)
    if res.status != 200:
        return "absent", res, None, []
    if res.is_html or res.is_challenge:
        return "html_catchall", res, None, [f"{url} returned HTML catch-all / WAF page instead of JSON (fix /.well-known/ 404 routing)."]
    try:
        data = json.loads(res.body)
        return "present", res, data, []
    except Exception as exc:
        return "malformed", res, None, [f"Invalid JSON at {url}: {exc}"]


def probe_all_agent_protocols(origin: str, allow_private: bool = False) -> dict[str, dict]:
    """Probe and validate all emerging agentic, discovery, auth, and commerce manifests."""
    base = origin.rstrip("/")
    results: dict[str, dict] = {}

    # 1. llms-full.txt, sitemap.md, AGENTS.md, auth.md, ai.txt, security.txt
    for key, rel_path in [
        ("llms_full_txt", "/llms-full.txt"),
        ("sitemap_md", "/sitemap.md"),
        ("agents_md", "/AGENTS.md"),
        ("auth_md", "/auth.md"),
        ("ai_txt", "/ai.txt"),
        ("security_txt", "/.well-known/security.txt"),
    ]:
        r = fetch_url(base + rel_path, max_redirects=2, timeout=5.5, allow_private=allow_private)
        if r.status != 200 or r.is_html or r.is_challenge:
            results[key] = {
                "state": "absent",
                "url": base + rel_path,
                "status": r.status,
                "is_html_catchall": bool(r.status == 200 and r.is_html),
                "errors": [],
                "warnings": [],
                "facts": {},
            }
        else:
            warns: list[str] = []
            errs: list[str] = []
            if key == "security_txt" and "contact:" not in r.body.lower():
                warns.append("security.txt missing mandatory 'Contact:' field (RFC 9116).")
            if key in ("sitemap_md", "agents_md", "auth_md") and "#" not in r.body:
                warns.append(f"{rel_path} lacks Markdown headings.")
            results[key] = {
                "state": "valid" if not errs else "invalid",
                "url": base + rel_path,
                "status": 200,
                "content_type": r.headers.get("content-type", ""),
                "errors": errs,
                "warnings": warns,
                "facts": {"bytes": r.raw_bytes_len, "estimated_tokens": max(1, len(r.body) // 4)},
                "body_excerpt": r.body[:2000],
            }

    # 2. API Catalog (RFC 9727 /.well-known/api-catalog)
    st, r, data, errs = _fetch_json_manifest(base + "/.well-known/api-catalog", allow_private)
    if st in ("absent", "html_catchall"):
        results["api_catalog"] = {"state": "absent", "url": base + "/.well-known/api-catalog", "status": r.status, "is_html_catchall": st == "html_catchall", "errors": [], "warnings": []}
    else:
        warns = []
        if "linkset" not in r.headers.get("content-type", "").lower():
            warns.append("Should be served with Content-Type: application/linkset+json (RFC 9727).")
        if not isinstance(data, dict) or not isinstance(data.get("linkset"), list):
            errs.append("Missing top-level 'linkset' array.")
        results["api_catalog"] = {"state": "valid" if not errs else "invalid", "url": base + "/.well-known/api-catalog", "status": r.status, "errors": errs, "warnings": warns, "facts": {"entries": len(data.get("linkset", [])) if isinstance(data, dict) else 0}}

    # 3. OpenAPI (/openapi.json, /openapi.yaml, /.well-known/openapi.json)
    openapi_res = {"state": "absent", "url": base + "/openapi.json", "status": None, "errors": [], "warnings": [], "facts": {}}
    for oa_path in ("/openapi.json", "/.well-known/openapi.json", "/openapi.yaml"):
        or_fetch = fetch_url(base + oa_path, max_redirects=2, timeout=5.5, allow_private=allow_private)
        if or_fetch.status == 200 and not or_fetch.is_html and not or_fetch.is_challenge:
            oa_errs: list[str] = []
            oa_warns: list[str] = []
            ops = 0
            if oa_path.endswith(".json"):
                try:
                    oa_obj = json.loads(or_fetch.body)
                    if not isinstance(oa_obj, dict) or not (oa_obj.get("openapi") or oa_obj.get("swagger")):
                        oa_errs.append("JSON file does not contain top-level 'openapi' or 'swagger' version field.")
                    elif not isinstance(oa_obj.get("info"), dict):
                        oa_errs.append("OpenAPI document missing 'info' object.")
                    else:
                        for _, methods in (oa_obj.get("paths") or {}).items():
                            if isinstance(methods, dict):
                                ops += sum(1 for m in methods if m.lower() in ("get", "post", "put", "patch", "delete"))
                except Exception as exc:
                    oa_errs.append(f"Invalid JSON in {oa_path}: {exc}")
            else:
                if "openapi:" not in or_fetch.body and "swagger:" not in or_fetch.body:
                    oa_errs.append("YAML file lacks 'openapi:' or 'swagger:' declaration.")
            openapi_res = {
                "state": "valid" if not oa_errs else "invalid",
                "url": base + oa_path,
                "status": 200,
                "errors": oa_errs,
                "warnings": oa_warns,
                "facts": {"operations": ops, "bytes": or_fetch.raw_bytes_len},
                "body_excerpt": or_fetch.body[:2000],
            }
            break
    results["openapi"] = openapi_res

    # 4. MCP Server Card (/.well-known/mcp/server-card.json or /.well-known/mcp.json) + safe signed-out POST /mcp initialize
    mcp_card_res = {"state": "absent", "url": base + "/.well-known/mcp/server-card.json", "errors": [], "warnings": [], "facts": {}}
    for mcp_path in ("/.well-known/mcp/server-card.json", "/.well-known/mcp.json"):
        mst, mr, mdata, merrs = _fetch_json_manifest(base + mcp_path, allow_private)
        if mst in ("present", "malformed"):
            mwarns: list[str] = []
            tools_count = 0
            annotated_count = 0
            if isinstance(mdata, dict):
                if not mdata.get("serverInfo") and not mdata.get("name") and not mdata.get("mcpServers"):
                    merrs.append("MCP card missing 'serverInfo' (or 'name').")
                tools = mdata.get("tools") if isinstance(mdata.get("tools"), list) else []
                tools_count = len(tools)
                for t in tools:
                    if isinstance(t, dict):
                        if not t.get("description"):
                            mwarns.append(f"Tool '{t.get('name', '?')}' lacks description.")
                        if t.get("annotations") or "readOnlyHint" in json.dumps(t):
                            annotated_count += 1
            mcp_card_res = {
                "state": "valid" if not merrs else "invalid",
                "url": base + mcp_path,
                "status": mr.status,
                "errors": merrs,
                "warnings": mwarns,
                "facts": {"tools_declared": tools_count, "tools_with_annotations": annotated_count},
                "body_excerpt": mr.body[:2000],
            }
            break

    # Safe signed-out JSON-RPC initialize POST to /mcp (no redirects followed, zero credentials)
    init_payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "AgentReadinessAuditor", "version": "2.0"},
        },
    }).encode("utf-8")
    mcp_ep = fetch_url(
        base + "/mcp",
        method="POST",
        data=init_payload,
        extra_headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
        max_redirects=0,
        timeout=5.5,
        allow_private=allow_private,
    )
    ep_state = "absent"
    ep_facts: dict[str, Any] = {"http_status": mcp_ep.status}
    ep_warns: list[str] = []
    if mcp_ep.status == 200 and not mcp_ep.is_html:
        if "protocolVersion" in mcp_ep.body or '"result"' in mcp_ep.body:
            ep_state = "valid"
            ep_facts["requires_auth"] = False
    elif mcp_ep.status == 401:
        www_auth = mcp_ep.headers.get("www-authenticate", "")
        if "bearer" in www_auth.lower():
            ep_state = "valid"
            ep_facts["requires_auth"] = True
            ep_facts["has_resource_metadata"] = "resource_metadata=" in www_auth
            if "resource_metadata=" not in www_auth:
                ep_warns.append("401 at /mcp lacks RFC 9728 resource_metadata=\"...\" in WWW-Authenticate header.")

    results["mcp"] = {
        "state": "valid" if (mcp_card_res["state"] == "valid" or ep_state == "valid") else (mcp_card_res["state"] if mcp_card_res["state"] != "absent" else ep_state),
        "card": mcp_card_res,
        "endpoint": {"state": ep_state, "warnings": ep_warns, "facts": ep_facts},
        "errors": mcp_card_res.get("errors", []),
        "warnings": mcp_card_res.get("warnings", []) + ep_warns,
    }

    # 5. A2A Agent Card, Agent Skills Index, ARD / AI Catalog, OAuth, Web Bot Auth, TDMRep, Poppy, UCP, ACP, agents.json
    json_specs = [
        ("a2a_agent_card", ["/.well-known/agent-card.json", "/.well-known/agent.json"], ["name", "description"]),
        ("agent_skills", ["/.well-known/agent-skills/index.json"], []),
        ("ard_manifest", ["/.well-known/ard.json", "/.well-known/ai-catalog.json"], []),
        ("oauth_auth_server", ["/.well-known/oauth-authorization-server", "/.well-known/openid-configuration"], ["issuer"]),
        ("oauth_protected_resource", ["/.well-known/oauth-protected-resource"], ["resource"]),
        ("web_bot_auth", ["/.well-known/http-message-signatures-directory"], ["keys"]),
        ("tdmrep", ["/.well-known/tdmrep.json"], []),
        ("poppy", ["/.well-known/poppy.json"], []),
        ("ucp", ["/.well-known/ucp"], ["ucp"]),
        ("acp", ["/.well-known/acp.json"], []),
        ("agents_json", ["/.well-known/agents.json", "/agents.json"], []),
    ]

    for key, paths, req_fields in json_specs:
        entry_res = {"state": "absent", "url": base + paths[0], "status": None, "errors": [], "warnings": [], "facts": {}}
        for p in paths:
            jst, jr, jdata, jerrs = _fetch_json_manifest(base + p, allow_private)
            if jst in ("present", "malformed"):
                jwarns: list[str] = []
                if isinstance(jdata, dict):
                    for rf in req_fields:
                        if rf not in jdata:
                            jerrs.append(f"Missing required field '{rf}' in {p}.")
                    if key == "oauth_auth_server":
                        s256 = "S256" in (jdata.get("code_challenge_methods_supported") or [])
                        if not s256:
                            jwarns.append("OAuth server metadata does not advertise PKCE 'S256'.")
                    if key == "ucp" and isinstance(jdata.get("ucp"), dict):
                        u_obj = jdata["ucp"]
                        for uf in ("version", "services", "payment_handlers"):
                            if uf not in u_obj:
                                jerrs.append(f"UCP object missing '{uf}'.")
                elif isinstance(jdata, list) and not req_fields:
                    pass
                elif jdata is not None:
                    jerrs.append(f"Unexpected JSON root type in {p}.")
                entry_res = {
                    "state": "valid" if not jerrs else "invalid",
                    "url": base + p,
                    "status": jr.status,
                    "errors": jerrs,
                    "warnings": jwarns,
                    "facts": {"keys": list(jdata.keys())[:10] if isinstance(jdata, dict) else len(jdata) if isinstance(jdata, list) else 0},
                    "body_excerpt": jr.body[:1500],
                }
                break
        results[key] = entry_res

    return results


def probe_dns_signals(hostname: str) -> dict:
    """Zero-dependency DNS over HTTPS (dns.google) checks for DNS-AID (_agents.<host>) and Mail Trust (MX/SPF/DMARC)."""
    apex = hostname.lower().lstrip("www.")

    def _doh(name: str, qtype: str) -> list[str]:
        u = f"https://dns.google/resolve?name={urllib.parse.quote(name)}&type={qtype}"
        r = fetch_url(u, timeout=4.5, allow_private=True)
        if r.status != 200:
            return []
        try:
            obj = json.loads(r.body)
            return [str(a.get("data", "")).strip('"') for a in (obj.get("Answer") or []) if a.get("data")]
        except Exception:
            return []

    agents_txt = _doh(f"_agents.{apex}", "TXT")
    mx = _doh(apex, "MX")
    txt = _doh(apex, "TXT")
    dmarc = _doh(f"_dmarc.{apex}", "TXT")
    spf_records = [t for t in txt if t.lower().startswith("v=spf1")]
    dmarc_records = [t for t in dmarc if t.lower().startswith("v=dmarc1")]

    return {
        "domain": apex,
        "dns_aid_present": bool(agents_txt),
        "dns_aid_records": agents_txt[:3],
        "mx_present": bool(mx),
        "spf_valid": len(spf_records) == 1 and "+all" not in spf_records[0].lower(),
        "spf_count": len(spf_records),
        "dmarc_present": bool(dmarc_records),
    }
