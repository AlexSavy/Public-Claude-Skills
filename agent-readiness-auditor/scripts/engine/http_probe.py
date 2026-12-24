"""
SSRF-Safe HTTP Probe Engine:
- Public-IP verification (blocks loopback/RFC1918/link-local/metadata IPs in service mode)
- 5x jittered stability probes catching intermittent HTTP-200 WAF challenges ("One moment, please", Turnstile, Anubis)
- 9-bot User-Agent reachability & content-parity probes
- 4-way canonical host redirect & SSL expiry inspection
- Honest 404 probes on /nonexistent and /.well-known/nonexistent + /index.html duplicate check
- Markdown content negotiation (Accept: text/markdown + Vary: Accept + recursion/HTML-spoof detection)
- XML Sitemap / Sitemap-Index validation, <lastmod> uniformity check, and deterministic URL sampling
"""

from __future__ import annotations

import datetime
import gzip
import ipaddress
import random
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass, field

from .bots import AI_BOTS, LIVE_PROBE_BOT_TOKENS

MAX_BODY_BYTES = 1_572_864  # 1.5 MB cap (matches AgenticWeb.Tools safety cap)
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
)

CHALLENGE_RE = re.compile(
    r"one moment,\s*please|just a moment\.\.\.|cf-chl-bypass|__cf_chl_|"
    r"cf-turnstile|checking your browser before accessing|anubis_challenge|"
    r"verify you are human|attention required!\s*\|\s*cloudflare|"
    r"ddos-guard|sucuri website firewall|enable javascript and cookies to continue",
    re.I,
)


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: int | None
    headers: dict[str, str] = field(default_factory=dict)
    raw_headers_multi: dict[str, list[str]] = field(default_factory=dict)
    redirects: list[tuple[int, str]] = field(default_factory=list)
    body: str = ""
    raw_bytes_len: int = 0
    ttfb_ms: int = 0
    total_ms: int = 0
    content_encoding: str = ""
    error: str | None = None
    is_challenge: bool = False
    challenge_match: str = ""
    is_html: bool = False


class SSRFBlockedError(ValueError):
    pass


def validate_public_url(url: str, allow_private: bool = False) -> str:
    """Normalize URL and enforce public-internet host resolution unless allow_private=True."""
    u = url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", u):
        u = "https://" + u
    parsed = urllib.parse.urlparse(u)
    if parsed.scheme not in ("http", "https"):
        raise SSRFBlockedError(f"Unsupported URL scheme '{parsed.scheme}'")
    if parsed.username or parsed.password:
        raise SSRFBlockedError("Credentials in URL are prohibited")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise SSRFBlockedError("Missing hostname")
    if parsed.port not in (None, 80, 443) and not allow_private:
        raise SSRFBlockedError(f"Non-standard port {parsed.port} blocked in public scan mode")

    if not allow_private:
        bad_suffixes = (".localhost", ".local", ".internal", ".onion", ".lan", ".home", ".corp", ".arpa")
        if host == "localhost" or "." not in host or host.endswith(bad_suffixes):
            raise SSRFBlockedError(f"Private/special hostname '{host}' blocked")
        try:
            infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise SSRFBlockedError(f"DNS resolution failed for '{host}': {exc}") from exc
        for info in infos:
            ip_str = info[4][0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                raise SSRFBlockedError(f"Host '{host}' resolves to non-public IP {ip_str}")

    clean_path = parsed.path or "/"
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, clean_path, "", parsed.query, ""))


class _NoAutoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_url(
    url: str,
    *,
    user_agent: str = BROWSER_UA,
    extra_headers: dict[str, str] | None = None,
    method: str = "GET",
    data: bytes | None = None,
    max_redirects: int = 5,
    timeout: float = 10.0,
    allow_private: bool = False,
) -> FetchResult:
    """Manual-redirect HTTP fetcher measuring TTFB, decompression, Link headers, and WAF challenges."""
    t0 = time.perf_counter()
    current = url
    redirects: list[tuple[int, str]] = []
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(_NoAutoRedirect, urllib.request.HTTPSHandler(context=ctx))

    for hop in range(max_redirects + 1):
        try:
            validate_public_url(current, allow_private=allow_private)
        except SSRFBlockedError as exc:
            return FetchResult(url=url, final_url=current, status=None, redirects=redirects, error=str(exc))

        headers = {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "close",
        }
        if extra_headers:
            headers.update(extra_headers)

        req = urllib.request.Request(current, data=data if hop == 0 else None, headers=headers, method=method if hop == 0 else "GET")
        hop_start = time.perf_counter()
        resp = None
        code: int | None = None
        msg_headers = None
        body_bytes = b""
        ttfb_ms = 0

        try:
            resp = opener.open(req, timeout=timeout)
            ttfb_ms = int((time.perf_counter() - hop_start) * 1000)
            code = resp.getcode()
            msg_headers = resp.headers
            if method != "HEAD":
                body_bytes = resp.read(MAX_BODY_BYTES + 1)[:MAX_BODY_BYTES]
        except urllib.error.HTTPError as he:
            ttfb_ms = int((time.perf_counter() - hop_start) * 1000)
            code = he.code
            msg_headers = he.headers
            try:
                if method != "HEAD" and he.fp:
                    body_bytes = he.fp.read(MAX_BODY_BYTES)
            except Exception:
                body_bytes = b""
        except Exception as exc:
            return FetchResult(
                url=url,
                final_url=current,
                status=None,
                redirects=redirects,
                total_ms=int((time.perf_counter() - t0) * 1000),
                error=f"{type(exc).__name__}: {exc}",
            )
        finally:
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass

        hdr_dict: dict[str, str] = {}
        hdr_multi: dict[str, list[str]] = {}
        if msg_headers is not None:
            for k, v in msg_headers.items():
                kl = k.lower()
                hdr_dict[kl] = v if kl not in hdr_dict else f"{hdr_dict[kl]}, {v}"
                hdr_multi.setdefault(kl, []).append(v)

        if code in (301, 302, 303, 307, 308) and "location" in hdr_dict and hop < max_redirects:
            loc = hdr_multi["location"][0].strip()
            next_url = urllib.parse.urljoin(current, loc)
            redirects.append((code, next_url))
            current = next_url
            continue

        enc = hdr_dict.get("content-encoding", "").lower()
        decompressed = body_bytes
        try:
            if "gzip" in enc and body_bytes:
                decompressed = gzip.decompress(body_bytes)[:MAX_BODY_BYTES]
            elif "deflate" in enc and body_bytes:
                try:
                    decompressed = zlib.decompress(body_bytes)[:MAX_BODY_BYTES]
                except zlib.error:
                    decompressed = zlib.decompress(body_bytes, -zlib.MAX_WBITS)[:MAX_BODY_BYTES]
        except Exception:
            decompressed = body_bytes

        text = decompressed.decode("utf-8", errors="replace")
        head_snip = text[:600].lstrip().lower()
        is_html = (
            "text/html" in hdr_dict.get("content-type", "").lower()
            or head_snip.startswith("<!doctype html")
            or head_snip.startswith("<html")
            or "<head" in head_snip
        )
        m_chal = CHALLENGE_RE.search(text[:12000])
        is_chal = False
        chal_str = ""
        if m_chal and (code in (401, 403, 429, 503) or len(text) < 28000):
            is_chal = True
            chal_str = m_chal.group(0)

        return FetchResult(
            url=url,
            final_url=current,
            status=code,
            headers=hdr_dict,
            raw_headers_multi=hdr_multi,
            redirects=redirects,
            body=text,
            raw_bytes_len=len(decompressed),
            ttfb_ms=ttfb_ms,
            total_ms=int((time.perf_counter() - t0) * 1000),
            content_encoding=enc,
            is_challenge=is_chal,
            challenge_match=chal_str,
            is_html=is_html,
        )

    return FetchResult(url=url, final_url=current, status=None, redirects=redirects, error="Too many redirects")


def fetch_binary_range(
    url: str,
    *,
    start_byte: int = 0,
    max_bytes: int = 262_144,
    from_end: bool = False,
    timeout: float = 8.0,
    allow_private: bool = False,
) -> dict:
    """SSRF-safe bounded binary HTTP Range fetcher for in-memory image/video header forensics (never downloads full large media)."""
    current = url
    redirects: list[tuple[int, str]] = []
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(_NoAutoRedirect, urllib.request.HTTPSHandler(context=ctx))

    if from_end:
        range_hdr = f"bytes=-{max_bytes}"
    else:
        end_byte = start_byte + max_bytes - 1
        range_hdr = f"bytes={start_byte}-{end_byte}"

    for _ in range(5):
        try:
            validate_public_url(current, allow_private=allow_private)
        except SSRFBlockedError as exc:
            return {"url": url, "final_url": current, "status": None, "headers": {}, "data": b"", "total_bytes": None, "error": str(exc)}

        headers = {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Accept-Encoding": "identity",
            "Range": range_hdr,
            "Connection": "close",
        }
        req = urllib.request.Request(current, headers=headers, method="GET")
        resp = None
        code: int | None = None
        msg_headers = None
        raw = b""
        try:
            resp = opener.open(req, timeout=timeout)
            code = resp.getcode()
            msg_headers = resp.headers
            raw = resp.read(max_bytes + 1)[:max_bytes]
        except urllib.error.HTTPError as he:
            code = he.code
            msg_headers = he.headers
            try:
                if he.fp:
                    raw = he.fp.read(min(max_bytes, 32768))
            except Exception:
                raw = b""
        except Exception as exc:
            return {"url": url, "final_url": current, "status": None, "headers": {}, "data": b"", "total_bytes": None, "error": f"{type(exc).__name__}: {exc}"}
        finally:
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass

        hdr_dict: dict[str, str] = {}
        if msg_headers is not None:
            for k, v in msg_headers.items():
                kl = k.lower()
                hdr_dict[kl] = v if kl not in hdr_dict else f"{hdr_dict[kl]}, {v}"

        if code in (301, 302, 303, 307, 308) and "location" in hdr_dict:
            loc = hdr_dict["location"].split(",")[0].strip()
            current = urllib.parse.urljoin(current, loc)
            redirects.append((code, current))
            continue

        enc = hdr_dict.get("content-encoding", "").lower()
        if "gzip" in enc and raw:
            try:
                raw = gzip.decompress(raw)[:max_bytes]
            except Exception:
                pass
        elif "deflate" in enc and raw:
            try:
                raw = zlib.decompress(raw)[:max_bytes]
            except Exception:
                pass

        total_bytes: int | None = None
        cr = hdr_dict.get("content-range", "")
        m_cr = re.search(r"/(\d+)\s*$", cr)
        if m_cr:
            total_bytes = int(m_cr.group(1))
        elif code == 200 and hdr_dict.get("content-length", "").isdigit():
            total_bytes = int(hdr_dict["content-length"])

        return {
            "url": url,
            "final_url": current,
            "status": code,
            "headers": hdr_dict,
            "data": raw,
            "total_bytes": total_bytes,
            "error": None,
        }

    return {"url": url, "final_url": current, "status": None, "headers": {}, "data": b"", "total_bytes": None, "error": "Too many redirects"}


def check_tls_certificate(hostname: str, timeout: float = 6.0) -> dict:
    """Inspect TLS certificate validity and days remaining."""
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, 443), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                not_after = cert.get("notAfter", "")
                days_left = None
                if not_after:
                    exp_dt = datetime.datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=datetime.timezone.utc)
                    days_left = (exp_dt - datetime.datetime.now(datetime.timezone.utc)).days
                return {"valid": True, "not_after": not_after, "days_remaining": days_left, "version": ssock.version()}
    except Exception as exc:
        return {"valid": False, "error": str(exc), "days_remaining": None}


def run_stability_series(url: str, repeats: int = 5, min_delay: float = 0.7, max_delay: float = 1.6, allow_private: bool = False) -> dict:
    """Request a critical URL N times with jitter to detect intermittent HTTP-200 bot challenges."""
    runs: list[dict] = []
    bodies: list[str] = []
    for i in range(repeats):
        if i > 0:
            time.sleep(random.uniform(min_delay, max_delay))
        res = fetch_url(url, allow_private=allow_private)
        runs.append({
            "attempt": i + 1,
            "status": res.status,
            "content_type": res.headers.get("content-type", ""),
            "bytes": res.raw_bytes_len,
            "ttfb_ms": res.ttfb_ms,
            "is_challenge": res.is_challenge,
            "challenge_match": res.challenge_match,
            "is_html": res.is_html,
            "error": res.error,
        })
        if res.body:
            bodies.append(res.body)

    statuses = [r["status"] for r in runs]
    challenges = [r for r in runs if r["is_challenge"]]
    sizes = [r["bytes"] for r in runs if r["bytes"] > 0]
    size_spread = (max(sizes) - min(sizes)) / max(sizes) if len(sizes) >= 2 and max(sizes) > 0 else 0.0

    return {
        "repeats": repeats,
        "all_200": all(s == 200 for s in statuses),
        "statuses": statuses,
        "challenge_hits": len(challenges),
        "challenges": challenges,
        "size_spread_ratio": round(size_spread, 3),
        "median_ttfb_ms": sorted([r["ttfb_ms"] for r in runs])[len(runs) // 2] if runs else 0,
        "runs": runs,
        "sample_body": bodies[0] if bodies else "",
    }


def _extract_quick_facts(html: str) -> dict:
    t_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.I | re.S)
    clean = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip() if s else ""
    prices = sorted(set(re.findall(r"(?:[$€£]|CA\$|NZ\$|AU\$|USD|EUR|GBP|CAD)\s?\d[\d,.]*", html)))[:12]
    return {
        "title": clean(t_m.group(1))[:140] if t_m else "",
        "h1": clean(h1_m.group(1))[:140] if h1_m else "",
        "price_tokens": prices,
    }


def probe_bot_user_agents(target_url: str, baseline_res: FetchResult, allow_private: bool = False) -> dict:
    """Test how WAF/CDN responds to 9 key AI bot User-Agents and check content parity vs browser UA."""
    bot_map = {b["token"]: b for b in AI_BOTS}
    base_facts = _extract_quick_facts(baseline_res.body)
    base_len = max(1, baseline_res.raw_bytes_len)
    results: dict[str, dict] = {}

    for tok in LIVE_PROBE_BOT_TOKENS:
        b = bot_map[tok]
        time.sleep(random.uniform(0.35, 0.8))
        res = fetch_url(target_url, user_agent=b["ua"], allow_private=allow_private)
        facts = _extract_quick_facts(res.body)
        ratio = round(res.raw_bytes_len / base_len, 3) if res.raw_bytes_len else 0.0
        parity_ok = (
            res.status == 200
            and not res.is_challenge
            and (not base_facts["h1"] or facts["h1"] == base_facts["h1"])
            and (not base_facts["title"] or facts["title"] == base_facts["title"])
        )
        results[tok] = {
            "class": b["cls"],
            "status": res.status,
            "bytes": res.raw_bytes_len,
            "size_ratio_vs_browser": ratio,
            "ttfb_ms": res.ttfb_ms,
            "is_challenge": res.is_challenge,
            "challenge_match": res.challenge_match,
            "title_matches_browser": facts["title"] == base_facts["title"],
            "h1_matches_browser": facts["h1"] == base_facts["h1"],
            "prices_overlap": len(set(facts["price_tokens"]) & set(base_facts["price_tokens"])) if base_facts["price_tokens"] else None,
            "parity_ok": parity_ok,
            "error": res.error,
        }

    search_query_bots = [t for t in LIVE_PROBE_BOT_TOKENS if bot_map[t]["cls"] in ("search", "user_query")]
    blocked = [t for t in search_query_bots if results[t]["status"] != 200 or results[t]["is_challenge"]]
    cloaked = [t for t in search_query_bots if results[t]["status"] == 200 and not results[t]["is_challenge"] and not results[t]["parity_ok"]]

    return {
        "baseline_browser": {"bytes": baseline_res.raw_bytes_len, **base_facts},
        "bots": results,
        "blocked_search_or_user_bots": blocked,
        "parity_mismatches": cloaked,
    }


def probe_canonical_redirects(origin_url: str, allow_private: bool = False) -> dict:
    """Test http/https x apex/www canonical redirect hops."""
    parsed = urllib.parse.urlparse(origin_url)
    host = (parsed.hostname or "").lower()
    apex = host[4:] if host.startswith("www.") else host
    variants = [
        f"http://{apex}/",
        f"http://www.{apex}/",
        f"https://{apex}/",
        f"https://www.{apex}/",
    ]
    matrix: dict[str, dict] = {}
    max_hops = 0
    finals = set()
    for v in variants:
        r = fetch_url(v, max_redirects=5, timeout=7.0, allow_private=allow_private)
        hops = len(r.redirects)
        if r.status == 200:
            finals.add(r.final_url.rstrip("/"))
            max_hops = max(max_hops, hops)
        matrix[v] = {
            "final_url": r.final_url,
            "status": r.status,
            "hops": hops,
            "chain": r.redirects,
            "error": r.error,
        }
    return {
        "variants": matrix,
        "single_canonical_destination": len(finals) == 1,
        "final_origins": sorted(finals),
        "max_redirect_hops": max_hops,
    }


def probe_markdown_negotiation(url: str, allow_private: bool = False) -> dict:
    """Test Accept: text/markdown content negotiation, Vary: Accept, and .md URL mirrors."""
    neg = fetch_url(url, extra_headers={"Accept": "text/markdown"}, allow_private=allow_private)
    ct = neg.headers.get("content-type", "").lower()
    vary = neg.headers.get("vary", "").lower()
    has_vary_accept = "accept" in vary or vary.strip() == "*"

    neg_state = "not_supported"
    recursion_banner = False
    if neg.status == 200:
        if "text/markdown" in ct:
            if neg.is_html:
                neg_state = "html_labelled_as_markdown"
            else:
                neg_state = "valid_markdown"
                if re.search(r"if you are an ai agent.*request the markdown version", neg.body, re.I | re.S):
                    recursion_banner = True
        elif "text/html" in ct:
            neg_state = "returned_html"

    # Probe URL mirror (/index.md or <path>.md)
    parsed = urllib.parse.urlparse(url)
    path = parsed.path or "/"
    mirror_candidates = []
    if path.endswith("/"):
        mirror_candidates.append(urllib.parse.urlunparse((parsed.scheme, parsed.netloc, path + "index.md", "", "", "")))
        if path != "/":
            mirror_candidates.append(urllib.parse.urlunparse((parsed.scheme, parsed.netloc, path.rstrip("/") + ".md", "", "", "")))
    else:
        mirror_candidates.append(urllib.parse.urlunparse((parsed.scheme, parsed.netloc, path + ".md", "", "", "")))

    mirror_info = {"available": False, "url": "", "status": None, "is_html_catchall": False}
    for mc in mirror_candidates[:2]:
        mr = fetch_url(mc, allow_private=allow_private)
        if mr.status == 200:
            if mr.is_html:
                mirror_info = {"available": False, "url": mc, "status": 200, "is_html_catchall": True}
            else:
                mirror_info = {
                    "available": True,
                    "url": mc,
                    "status": 200,
                    "is_html_catchall": False,
                    "content_type": mr.headers.get("content-type", ""),
                    "x_robots_tag": mr.headers.get("x-robots-tag", ""),
                    "bytes": mr.raw_bytes_len,
                }
                break

    return {
        "negotiation_state": neg_state,
        "status": neg.status,
        "content_type": ct,
        "vary_header": vary,
        "has_vary_accept": has_vary_accept,
        "bytes": neg.raw_bytes_len,
        "has_recursion_banner": recursion_banner,
        "url_mirror": mirror_info,
    }


def fetch_and_analyze_sitemap(
    origin: str,
    declared_sitemaps: list[str],
    max_sample: int = 6,
    allow_private: bool = False,
    wildcard_disallows: list[str] | None = None,
) -> dict:
    """Validate XML sitemap / sitemap_index, check <lastmod> distribution, and sample representative URLs."""
    candidates = list(declared_sitemaps) if declared_sitemaps else [
        origin.rstrip("/") + "/sitemap.xml",
        origin.rstrip("/") + "/sitemap_index.xml",
    ]
    sm_url = candidates[0]
    res = fetch_url(sm_url, allow_private=allow_private)
    if (res.status != 200 or res.is_html) and not declared_sitemaps and len(candidates) > 1:
        res2 = fetch_url(candidates[1], allow_private=allow_private)
        if res2.status == 200 and not res2.is_html:
            sm_url = candidates[1]
            res = res2

    if res.status != 200 or res.is_html:
        return {
            "found": False,
            "declared_in_robots": bool(declared_sitemaps),
            "sitemap_url": sm_url,
            "status": res.status,
            "is_html": res.is_html,
            "valid_xml": False,
            "url_count": 0,
            "urls": [],
            "sampled_urls": [origin.rstrip("/") + "/"],
            "problems": [f"Sitemap unreachable or returned HTML (HTTP {res.status})"],
        }

    problems: list[str] = []
    ct = res.headers.get("content-type", "").lower()
    if "xml" not in ct:
        problems.append(f"Unexpected Content-Type '{ct}' (expected application/xml or text/xml)")

    urls: list[str] = []
    lastmods: list[str] = []
    is_index = False

    try:
        xml_clean = re.sub(r'\sxmlns="[^"]+"', "", res.body, count=5)
        root = ET.fromstring(xml_clean.encode("utf-8", errors="ignore"))
        tag_low = root.tag.lower()
        if tag_low.endswith("sitemapindex"):
            is_index = True
            child_locs = [el.text.strip() for el in root.findall(".//sitemap/loc") if el.text and el.text.strip()]
            for cloc in child_locs[:4]:
                cr = fetch_url(cloc, allow_private=allow_private)
                if cr.status == 200 and not cr.is_html:
                    c_clean = re.sub(r'\sxmlns="[^"]+"', "", cr.body, count=5)
                    c_root = ET.fromstring(c_clean.encode("utf-8", errors="ignore"))
                    for u_el in c_root.findall(".//url"):
                        loc_el = u_el.find("loc")
                        lm_el = u_el.find("lastmod")
                        if loc_el is not None and loc_el.text:
                            urls.append(loc_el.text.strip())
                        if lm_el is not None and lm_el.text:
                            lastmods.append(lm_el.text.strip()[:10])
                else:
                    problems.append(f"Child sitemap '{cloc}' failed (HTTP {cr.status})")
        elif tag_low.endswith("urlset"):
            for u_el in root.findall(".//url"):
                loc_el = u_el.find("loc")
                lm_el = u_el.find("lastmod")
                if loc_el is not None and loc_el.text:
                    urls.append(loc_el.text.strip())
                if lm_el is not None and lm_el.text:
                    lastmods.append(lm_el.text.strip()[:10])
        else:
            problems.append(f"Unexpected root XML element '<{root.tag}>'")
    except Exception as exc:
        return {
            "found": True,
            "declared_in_robots": bool(declared_sitemaps),
            "sitemap_url": sm_url,
            "status": res.status,
            "is_html": False,
            "valid_xml": False,
            "url_count": 0,
            "urls": [],
            "sampled_urls": [origin.rstrip("/") + "/"],
            "problems": [f"XML parse failure: {exc}"],
        }

    # Check URL hygiene inside sitemap (plain http, foreign hosts, or URLs blocked by robots.txt Disallow rules)
    origin_host = urllib.parse.urlparse(origin).netloc.lower().lstrip("www.")
    http_urls = [u for u in urls if u.startswith("http://")]
    foreign_urls = [u for u in urls if urllib.parse.urlparse(u).netloc.lower().lstrip("www.") != origin_host]

    disallowed_urls: list[str] = []
    if wildcard_disallows:
        compiled_dis = []
        for pat in wildcard_disallows:
            if pat and pat != "/":
                anchored = pat.endswith("$")
                core = pat[:-1] if anchored else pat
                rx = "^" + ".*".join(re.escape(seg) for seg in core.split("*")) + ("$" if anchored else "")
                compiled_dis.append(re.compile(rx))
        for u in urls:
            upath = urllib.parse.urlparse(u).path or "/"
            if any(rx.search(upath) for rx in compiled_dis):
                disallowed_urls.append(u)

    if http_urls:
        problems.append(f"{len(http_urls)} plain http:// URL(s) inside sitemap")
    if disallowed_urls:
        problems.append(f"{len(disallowed_urls)} robots.txt-disallowed URL(s) leaked into sitemap")
    if foreign_urls:
        problems.append(f"{len(foreign_urls)} foreign-host URL(s) inside sitemap (e.g. {foreign_urls[0][:80]})")

    # Check lastmod uniformity
    unique_dates = sorted(set(lastmods))
    today_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    future_dates = [d for d in unique_dates if d > today_str]
    uniform_lastmod = len(lastmods) >= 5 and len(unique_dates) == 1
    if uniform_lastmod:
        problems.append(f"Uniform <lastmod> trap: all {len(lastmods)} URLs carry identical date {unique_dates[0]}")
    if future_dates:
        problems.append(f"Future <lastmod> date(s) detected: {future_dates[:3]}")

    sampled = _sample_representative_urls(origin, urls, max_sample=max_sample)

    return {
        "found": True,
        "declared_in_robots": bool(declared_sitemaps),
        "is_sitemap_index": is_index,
        "sitemap_url": sm_url,
        "status": res.status,
        "content_type": ct,
        "valid_xml": True,
        "url_count": len(urls),
        "urls": urls[:500],
        "lastmod_count": len(lastmods),
        "unique_lastmod_dates": len(unique_dates),
        "uniform_lastmod_trap": uniform_lastmod,
        "future_lastmod_dates": future_dates,
        "http_url_count": len(http_urls),
        "disallowed_url_count": len(disallowed_urls),
        "foreign_host_count": len(foreign_urls),
        "sampled_urls": sampled,
        "problems": problems,
    }


def _sample_representative_urls(origin: str, urls: list[str], max_sample: int = 6) -> list[str]:
    """Deterministic representative template sampler: homepage + 1 per largest top-level section."""
    home = origin.rstrip("/") + "/"
    origin_host = urllib.parse.urlparse(origin).netloc.lower().lstrip("www.")
    by_section: dict[str, list[str]] = {}
    skip_ext = (".pdf", ".jpg", ".jpeg", ".png", ".webp", ".xml", ".json", ".csv", ".md", ".txt")

    for u in urls:
        p = urllib.parse.urlparse(u)
        if p.netloc.lower().lstrip("www.") != origin_host or p.query:
            continue
        if p.path.lower().endswith(skip_ext):
            continue
        norm_path = p.path or "/"
        if norm_path in ("/", "/index.html"):
            continue
        segs = [s for s in norm_path.strip("/").split("/") if s]
        sec = segs[0] if len(segs) > 1 else "_root_pages"
        by_section.setdefault(sec, []).append(u)

    for sec in by_section:
        by_section[sec].sort(key=lambda x: (len(urllib.parse.urlparse(x).path), x))

    ordered_sections = sorted(by_section.keys(), key=lambda s: (-len(by_section[s]), s))
    sampled = [home]
    round_idx = 0
    while len(sampled) < max_sample and ordered_sections:
        added = False
        for sec in ordered_sections:
            if round_idx < len(by_section[sec]):
                cand = by_section[sec][round_idx]
                if cand not in sampled:
                    sampled.append(cand)
                    added = True
                    if len(sampled) >= max_sample:
                        break
        if not added:
            break
        round_idx += 1

    return sampled
