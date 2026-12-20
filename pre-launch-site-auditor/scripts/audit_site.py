#!/usr/bin/env python3
"""Universal Pre-Launch Website Error, Anti-AI, UX/Safari, SEO/Schema, EXIF/Neural, Server & Email DNS Auditor.

CMS-agnostic (WordPress, Shopify, Webflow, Next.js, Joomla, Drupal, Static/Custom) and cross-platform
(Windows, macOS, Linux) Python 3.10+ scanner for Claude Code & Antigravity.

NON-DESTRUCTIVE GUARANTEE:
  Never modifies site files, settings, DNS, or media. Writes only diagnostic Markdown and JSON
  deliverables into `--out-dir`. The only data the skill sends to the site is one labeled test
  per form (during Phase 2.5), and only with owner permission.

Outputs:
  1. `AUDIT_REPORT_<domain>_<date>.md` — comprehensive 12-section (97-check) diagnostic Markdown report
     with embedded Site-Owner & Developer Reference Explanations (Why It Matters + CMS-Agnostic How-To-Fix)
  2. `FIX_SPEC_<domain>_<date>.md`     — prioritized engineering ticket specification (`P0` -> `P1` -> `WARN`)
  3. `audit_data_<domain>_<date>.json` — structured machine-readable findings (including `crawled_urls`)
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import os
import pathlib
import re
import socket
import ssl
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
FALLBACK_SCANNER_UA = "pre-launch-site-auditor/1.0 (+https://github.com/AlexSavy/Public-Claude-Skills)"
_HOST_PREFERS_SCANNER_UA: set[str] = set()
GOOGLEBOT_UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
BINGBOT_UA = "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"
OAI_UA = (
    "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; "
    "OAI-SearchBot/1.0; +https://openai.com/searchbot"
)

STOPWORDS = {
    "and", "the", "for", "with", "from", "that", "this", "your", "our", "are", "was", "were",
    "how", "what", "why", "who", "can", "all", "not", "you", "best", "top", "online", "site",
    "will", "have", "has", "had", "into", "more", "than", "when", "also", "only", "each", "their",
    "les", "des", "une", "dans", "pour", "sur", "par", "avec", "est", "que", "qui", "aux", "plus", "vous",
    "der", "die", "das", "und", "für", "mit", "von", "auf", "den", "dem", "eine", "einer", "nicht", "sie",
    "jak", "dla", "czy", "lub", "oraz", "jest", "nie", "się", "aby", "przy",
    "del", "los", "las", "para", "con", "una", "por", "como", "más", "pero", "sus",
    "та", "і", "й", "у", "в", "на", "до", "за", "із", "зі", "що", "як", "для", "про", "або", "не", "це",
    "від", "але", "при", "під", "над", "між", "щоб", "який", "яка", "які", "адже", "тому", "лише",
    "или", "что", "как", "это", "при", "без", "под", "все", "так", "его",
}

FUNCTION_WORDS = {
    "the", "and", "to", "of", "in", "a", "for", "is", "on", "with", "that", "by", "at", "from", "or", "as",
    "de", "la", "le", "et", "les", "des", "en", "un", "une", "du", "au", "pour", "dans", "sur",
    "der", "die", "das", "und", "in", "den", "von", "zu", "mit", "auf", "für", "ist", "im",
    "el", "la", "de", "que", "y", "en", "los", "del", "se", "las", "por", "un", "para", "con",
    "i", "w", "na", "z", "do", "że", "nie", "o", "jak", "dla", "od", "po",
    "і", "в", "та", "на", "з", "у", "до", "що", "не", "за", "для", "як", "від", "або", "це", "по",
    "и", "в", "на", "с", "не", "что", "по", "для", "как", "к", "из", "от", "за", "или",
}

PLACEHOLDER_PATTERNS = [
    ("lorem ipsum placeholder", re.compile(r"\blorem\s+ipsum\b", re.I)),
    ("TODO / FIXME / TBD marker", re.compile(r"\b(?:TODO|FIXME|TBD)\b")),
    ("[INSERT] / [DATA] bracket token", re.compile(r"\[(?:DATA|INSERT|TODO|PLACEHOLDER|BRAND|ДАНІ)[^\]]*\]", re.I)),
    ("Unexpanded template variable", re.compile(r"\{(?:page_url|site_name|brand_name)\}|\{\{\s*\.\w+|\$t[A-Z]\w+")),
    ("SSG 'raw HTML omitted' comment", re.compile(r"<!--\s*raw HTML omitted\s*-->", re.I)),
    ("Unrendered LaTeX expression", re.compile(r"\\text\{|\\frac\{|\$\$[^$]+\$\$")),
    ("UTF-8 mojibake encoding corruption", re.compile(r"Г©|Г |Г¨|РЎР|РџР|â€”|â€™|Ã©|Ã¨|Ã¼|Ã¶")),
]

SECRET_PATTERNS = [
    ("OpenAI / LLM API Secret Key", re.compile(r"\bsk-(?:proj-|live-)?[A-Za-z0-9_\-]{24,}\b")),
    ("Stripe Live Secret Key", re.compile(r"\b(?:sk_live|rk_live)_[A-Za-z0-9]{20,}\b")),
    ("GitHub Personal Access Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Telegram Bot API Token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_\-]{33}\b")),
    ("PEM Private Key Block", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")),
]

AI_META_PATTERNS = [
    ("C2PA AI (TrainedAlgorithmicMedia)", re.compile(r"TrainedAlgorithmicMedia|compositeWithTrainedAlgorithmicMedia|c2pa\.ai_generated", re.I)),
    ("Google AI / SynthID / Imagen", re.compile(r"Made with Google AI|SynthID|Google Imagen|Imagen\s*3", re.I)),
    ("OpenAI / DALL-E / ChatGPT", re.compile(r"DALL[·\- ]?E|ChatGPT\s+Image|OpenAI", re.I)),
    ("Midjourney", re.compile(r"Midjourney", re.I)),
    ("Stable Diffusion / Automatic1111", re.compile(r"Stable Diffusion|Automatic1111|Negative prompt:|Steps:\s*\d+,\s*Sampler:", re.I)),
    ("ComfyUI / Flux", re.compile(r"ComfyUI|Black Forest Labs|FLUX\.1", re.I)),
    ("Adobe Firefly / Generative Fill", re.compile(r"Adobe Firefly|Generative Fill", re.I)),
    ("Ideogram / Leonardo / Recraft", re.compile(r"Ideogram|Leonardo\.Ai|Recraft", re.I)),
]

# --- Section 7: Anti-AI Text, Formatting, Code & Visual Detectors ---
AI_CLICHE_PATTERNS = [
    ("delve / delving into", re.compile(r"\bdelv(?:e|es|ing)\s+into\b", re.I)),
    ("in today's fast-paced / digital world", re.compile(r"\bin\s+today['’]s\s+(?:fast-paced|digital|ever-evolving)\b", re.I)),
    ("game-changer", re.compile(r"\bgame[-\s]changer\b", re.I)),
    ("rich tapestry / ever-evolving landscape", re.compile(r"\b(?:rich\s+tapestry|ever-evolving\s+landscape|testament\s+to)\b", re.I)),
    ("seamless experience / integration", re.compile(r"\bseamless\s+(?:experience|integration|journey)\b", re.I)),
    ("it is important to note that", re.compile(r"\bit\s+is\s+(?:important|worth)\s+to\s+note\s+that\b", re.I)),
    ("in conclusion / to sum up", re.compile(r"\b(?:in\s+conclusion,\s+it\s+is|to\s+sum\s+up,\s+whether)\b", re.I)),
    ("in der heutigen schnelllebigen Welt (DE)", re.compile(r"\bin\s+der\s+heutigen\s+(?:schnelllebigen\s+)?Welt\b", re.I)),
    ("dans le monde actuel (FR)", re.compile(r"\bdans\s+le\s+monde\s+(?:actuel|numérique\s+d'aujourd'hui)\b", re.I)),
    ("w dzisiejszym świecie (PL)", re.compile(r"\bw\s+dzisiejszym\s+(?:dynamicznym\s+)?świecie\b", re.I)),
    ("у сучасному світі / давайте розберемося (UK)", re.compile(r"\b(?:у\s+сучасному\s+(?:динамічному\s+)?світі|давайте\s+розберемося|ключов(?:ий|им|і)\s+аспект\w*)\b", re.I)),
]

VIBECODE_PATTERNS = [
    ("AI coder comment (Simulated API / Placeholder)", re.compile(r"//\s*(?:Simulated\s+API|Add\s+your\s+logic|Placeholder|Replace\s+with\s+actual|Mock\s+data)|/\*\s*(?:Add\s+your\s+logic|Placeholder|TODO:\s*implement)", re.I)),
    ("Generated-by tool signature", re.compile(r"Generated\s+by\s+(?:ChatGPT|Claude|v0\.dev|Bolt\.new|Lovable|Cursor)", re.I)),
    ("Placeholder email (example@example.com)", re.compile(r"\b(?:example|test|user|yourname|info)@example\.(?:com|org)\b", re.I)),
    ("Fictional US phone (+1 555)", re.compile(r"(?:\+1[\s\-]?)?\(555\)[\s\-]?\d{3}[\s\-]?\d{4}|\b555-\d{3}-\d{4}\b")),
    ("Placeholder street/company (123 Main St / Acme Corp)", re.compile(r"\b(?:123\s+Main\s+(?:St|Street)|Acme\s+Corp(?:oration)?)\b", re.I)),
    ("Placeholder person (John Doe / Jane Smith)", re.compile(r"\b(?:John\s+Doe|Jane\s+Doe|Jane\s+Smith)\b")),
]

RAW_MARKDOWN_PATTERNS = [
    ("Unrendered **bold** asterisks", re.compile(r"\*\*[^\s*][^*]{1,55}[^\s*]\*\*")),
    ("Unrendered ### heading hashes", re.compile(r"(?:^|\s)#{2,4}\s+[A-ZА-ЯІЇЄҐŁŚŻŹĆŃÄÖÜÉÈÊ]")),
    ("Unrendered [anchor](url) Markdown link", re.compile(r"\[[^\]]{2,50}\]\(https?://[^)\s]+\)")),
]

BOLD_COLON_LI_RX = re.compile(
    r"<li\b[^>]*>\s*(?:<p\b[^>]*>\s*)?<(?:strong|b)\b[^>]*>[^<]{2,75}?(?:[:—–]\s*</(?:strong|b)>|</(?:strong|b)>\s*[:—–])",
    re.I,
)
LI_TAG_RX = re.compile(r"<li\b[^>]*>", re.I)
SCRIPT_STYLE_STRIP_RX = re.compile(
    r"<(?:script|style|noscript|template)\b[^>]*>.*?</(?:script|style|noscript|template)>",
    re.I | re.S,
)

ZW_WATERMARK_RX = re.compile(r"[\u200b\u200c\u2060\u00ad]")
EMOJI_UI_RX = re.compile(r"[🚀✨⚡🔒💎🔥🎯💡🌟🏆💰🎉🧠🛡️👑]")
GRADIENT_TEXT_CSS_RX = re.compile(r"(?:-webkit-)?background-clip\s*:\s*text\b|\bbg-clip-text\b", re.I)
FOMO_COUNTER_RX = re.compile(
    r"\b(?:\d[\d,\s]{1,5}\s+(?:users|players|people|visitors|shoppers)\s+online|зараз\s+(?:онлайн|на\s+сайті)\s*[:\-]?\s*\d+)\b",
    re.I,
)

AI_FILENAME_RX = re.compile(
    r"(?:ChatGPT[\s_\-]*Image|DALL[·_\-\s]*E|ComfyUI_|Midjourney|Leonardo_|flux[_\-]|ideogram|"
    r"(?:^|/)[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(?:webp|png|jpe?g))",
    re.I,
)
STOCK_PLACEHOLDER_HOSTS = (
    "images.unsplash.com", "plus.unsplash.com", "i.pravatar.cc", "pravatar.cc",
    "randomuser.me", "picsum.photos", "placehold.co", "via.placeholder.com", "ui-avatars.com",
)
AI_RAW_GEN_DIMENSIONS = {
    (1024, 1024), (1792, 1024), (1024, 1792), (1344, 768), (768, 1344),
    (1536, 1024), (1024, 1536), (1152, 896), (896, 1152), (1216, 832), (832, 1216),
}

CLOAKED_REDIRECT_PREFIXES = ("/go/", "/out/", "/recommends/", "/refer/")
JUNK_ANCHOR_TEXTS = {
    "click here", "here", "read more", "learn more", "more", "link",
    "тут", "сюди", "детальніше", "читати далі", "hier", "mehr", "cliquez ici", "tutaj",
}

WAF_CHALLENGE_RX = re.compile(
    r"<title>\s*(?:Just a moment|One moment, please|Attention Required!|Access denied|Bot Verification)",
    re.I,
)
UNICODE_FLAG_RX = re.compile(r"[\U0001F1E6-\U0001F1FF]{2}")
STARTER_SLUG_RX = re.compile(
    r"^/(?:hello-world|sample-page|sample-post|test-page|demo-page|lorem-ipsum)(?:/|$|\.html?)",
    re.I,
)
STARTER_COPY_RX = re.compile(
    r"Welcome to WordPress\.\s+This is your first post|This is an example page\.\s+It['’]s different from a blog post",
    re.I,
)
ARCHIVE_SLUG_RX = re.compile(
    r"^/(?:author|category|tag|tags|archive|archives)/[^/]+",
    re.I,
)
PRIVACY_SLUG_RX = re.compile(
    r"/(?:privacy|privacy-policy|datenschutz|confidentialite|politique-de-confidentialite|prywatnosc|polityka-prywatnosci|konfidentsiyn|privacidad)(?:/|$|\.html?)",
    re.I,
)
SOCIAL_ROOT_DOMAINS = {
    "facebook.com", "twitter.com", "x.com", "linkedin.com", "instagram.com",
    "youtube.com", "tiktok.com", "pinterest.com", "threads.net", "github.com",
}


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def http_error_301(self, req, fp, code, msg, headers):
        return fp

    http_error_302 = http_error_303 = http_error_307 = http_error_308 = http_error_301


def _http_fetch_once(
    url: str,
    *,
    ua: str,
    follow_redirects: bool,
    timeout: float,
    method: str,
    max_bytes: int,
) -> dict:
    ctx = ssl.create_default_context()
    handlers: list = [urllib.request.HTTPSHandler(context=ctx)]
    if not follow_redirects:
        handlers.append(NoRedirectHandler())
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(url, method=method, headers={"User-Agent": ua, "Accept": "*/*"})
    t0 = time.perf_counter()
    try:
        with opener.open(req, timeout=timeout) as resp:
            status = getattr(resp, "status", resp.getcode())
            headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read(max_bytes) if method != "HEAD" else b""
            final_url = resp.geturl()
            return {
                "ok": True,
                "status": status,
                "headers": headers,
                "body": body,
                "final_url": final_url,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000),
                "error": None,
            }
    except urllib.error.HTTPError as e:
        headers = {k.lower(): v for k, v in (e.headers.items() if e.headers else [])}
        try:
            body = e.read(max_bytes) if method != "HEAD" else b""
        except Exception:
            body = b""
        return {
            "ok": False,
            "status": e.code,
            "headers": headers,
            "body": body,
            "final_url": e.geturl() or url,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000),
            "error": str(e),
        }
    except Exception as e:
        return {
            "ok": False,
            "status": 0,
            "headers": {},
            "body": b"",
            "final_url": url,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000),
            "error": str(e),
        }


def http_fetch(
    url: str,
    *,
    ua: str = DEFAULT_UA,
    follow_redirects: bool = True,
    timeout: float = 12.0,
    method: str = "GET",
    max_bytes: int = 4_000_000,
) -> dict:
    """HTTP fetch with automatic TLS/User-Agent fallback for hosts (e.g. SiteGround)
    that drop connections when Python's TLS stack sends a Chrome browser User-Agent.
    """
    req_host = (urllib.parse.urlparse(url).hostname or "").lower()
    effective_ua = FALLBACK_SCANNER_UA if (ua == DEFAULT_UA and req_host in _HOST_PREFERS_SCANNER_UA) else ua
    res = _http_fetch_once(
        url,
        ua=effective_ua,
        follow_redirects=follow_redirects,
        timeout=timeout,
        method=method,
        max_bytes=max_bytes,
    )
    if res["status"] == 0 and effective_ua == DEFAULT_UA and req_host and req_host != "dns.google":
        retry = _http_fetch_once(
            url,
            ua=FALLBACK_SCANNER_UA,
            follow_redirects=follow_redirects,
            timeout=timeout,
            method=method,
            max_bytes=max_bytes,
        )
        if retry["status"] > 0:
            _HOST_PREFERS_SCANNER_UA.add(req_host)
            return retry
    return res


def trace_redirects(url: str, max_hops: int = 6) -> list[dict]:
    hops = []
    curr = url
    for _ in range(max_hops):
        r = http_fetch(curr, follow_redirects=False, timeout=10.0)
        loc = r["headers"].get("location", "")
        hops.append({"url": curr, "status": r["status"], "location": loc, "error": r["error"]})
        if r["status"] in (301, 302, 303, 307, 308) and loc:
            curr = urllib.parse.urljoin(curr, loc)
        else:
            break
    return hops


def doh_resolve(name: str, rtype: str = "A") -> dict:
    """Resolve DNS records cross-platform via Google DNS-over-HTTPS (works without dig/bind-utils)."""
    q = urllib.parse.urlencode({"name": name, "type": rtype})
    r = http_fetch(f"https://dns.google/resolve?{q}", timeout=8.0)
    if r["status"] != 200 or not r["body"]:
        return {"Status": -1, "Answer": [], "error": r["error"]}
    try:
        return json.loads(r["body"].decode("utf-8", errors="replace"))
    except Exception as e:
        return {"Status": -1, "Answer": [], "error": str(e)}


def inspect_ssl_cert(host: str, port: int = 443) -> dict:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=8.0) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                not_after = cert.get("notAfter", "")
                exp_dt = dt.datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=dt.timezone.utc)
                days_left = (exp_dt - dt.datetime.now(dt.timezone.utc)).days
                issuer = dict(x[0] for x in cert.get("issuer", ()))
                sans = [v for k, v in cert.get("subjectAltName", ()) if k == "DNS"]
                return {
                    "valid": True,
                    "days_left": days_left,
                    "not_after": not_after,
                    "issuer": issuer.get("organizationName") or issuer.get("commonName") or "Unknown",
                    "sans": sans,
                    "error": None,
                }
    except Exception as e:
        return {"valid": False, "days_left": 0, "not_after": "", "issuer": "", "sans": [], "error": str(e)}


class PageDOMParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_lang = ""
        self.head_count = 0
        self.in_title = False
        self.title_parts: list[str] = []
        self.in_h1 = False
        self.h1s: list[str] = []
        self._cur_h1: list[str] = []
        self.headings: list[tuple[int, str]] = []
        self._cur_heading_lvl = 0
        self._cur_heading: list[str] = []
        self.metas: list[dict] = []
        self.links_head: list[dict] = []
        self.anchors: list[dict] = []
        self._cur_a: dict | None = None
        self._cur_a_text: list[str] = []
        self.buttons_text: list[str] = []
        self._in_btn = False
        self._cur_btn: list[str] = []
        self.in_main = 0
        self.in_footer = 0
        self.footer_text_parts: list[str] = []
        self.main_text_parts: list[str] = []
        self.images: list[dict] = []
        self.svgs: list[dict] = []
        self._cur_svg: dict | None = None
        self.inputs: list[dict] = []
        self.textareas: list[dict] = []
        self.forms: list[dict] = []
        self.element_ids: set[str] = set()
        self.scripts: list[dict] = []
        self._in_ld_json = False
        self._cur_ld: list[str] = []
        self.ld_json_blocks: list[str] = []
        self._skip_text_depth = 0
        self.body_text_parts: list[str] = []
        self.in_body = False
        self.pre_code_blocks: list[str] = []
        self._in_pre = False
        self._cur_pre: list[str] = []
        self.paragraphs_strong_counts: list[int] = []
        self._in_p = False
        self._cur_p_strongs = 0
        self.videos: list[dict] = []
        self.tracks: list[dict] = []
        self.iframes: list[dict] = []
        self.dialogs: list[dict] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        t = tag.lower()
        ad = {k.lower(): (v if v is not None else "") for k, v in attrs}
        el_id = ad.get("id", "").strip()
        if el_id:
            self.element_ids.add(el_id)
        if t == "a" and ad.get("name", "").strip():
            self.element_ids.add(ad["name"].strip())
        if t == "html":
            self.html_lang = ad.get("lang", "").strip()
        elif t == "head":
            self.head_count += 1
        elif t == "body":
            self.in_body = True
        elif t == "title":
            self.in_title = True
        elif t in ("main", "article"):
            self.in_main += 1
        elif t == "footer":
            self.in_footer += 1
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            lvl = int(t[1])
            self._cur_heading_lvl = lvl
            self._cur_heading = []
            if lvl == 1:
                self.in_h1 = True
                self._cur_h1 = []
        elif t == "meta":
            self.metas.append(ad)
        elif t == "link":
            self.links_head.append(ad)
        elif t == "a":
            self._cur_a = {"attrs": ad, "in_main": self.in_main > 0}
            self._cur_a_text = []
        elif t == "button":
            self._in_btn = True
            self._cur_btn = []
        elif t == "img":
            self.images.append(ad)
        elif t == "svg":
            self._cur_svg = {"attrs": ad, "prims": 0, "paths": 0}
        elif self._cur_svg is not None and t in ("rect", "circle", "ellipse", "line", "polygon", "polyline"):
            self._cur_svg["prims"] += 1
        elif self._cur_svg is not None and t == "path":
            self._cur_svg["paths"] += 1
        elif t == "input":
            self.inputs.append(ad)
        elif t == "textarea":
            self.textareas.append(ad)
        elif t == "form":
            self.forms.append(ad)
        elif t == "video":
            self.videos.append(ad)
        elif t == "track":
            self.tracks.append(ad)
        elif t == "iframe":
            self.iframes.append(ad)
        elif t == "p":
            self._in_p = True
            self._cur_p_strongs = 0
        elif t in ("strong", "b") and self._in_p:
            self._cur_p_strongs += 1
        elif t == "pre":
            self._in_pre = True
            self._cur_pre = []
        elif t == "script":
            self.scripts.append(ad)
            if "ld+json" in ad.get("type", "").lower():
                self._in_ld_json = True
                self._cur_ld = []
            self._skip_text_depth += 1
        elif t in ("style", "noscript", "template"):
            self._skip_text_depth += 1

        if ad.get("role", "").lower() == "dialog":
            self.dialogs.append({"tag": t, "attrs": ad})

    def handle_endtag(self, tag: str):
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t in ("main", "article") and self.in_main > 0:
            self.in_main -= 1
        elif t == "footer" and self.in_footer > 0:
            self.in_footer -= 1
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            lvl = int(t[1])
            txt = " ".join("".join(self._cur_heading).split())
            if self._cur_heading_lvl == lvl:
                self.headings.append((lvl, txt))
                self._cur_heading_lvl = 0
            if lvl == 1 and self.in_h1:
                self.h1s.append(" ".join("".join(self._cur_h1).split()))
                self.in_h1 = False
        elif t == "a" and self._cur_a is not None:
            self._cur_a["text"] = " ".join("".join(self._cur_a_text).split())
            self.anchors.append(self._cur_a)
            self._cur_a = None
        elif t == "button" and self._in_btn:
            self.buttons_text.append(" ".join("".join(self._cur_btn).split()))
            self._in_btn = False
        elif t == "svg" and self._cur_svg is not None:
            rec = dict(self._cur_svg["attrs"])
            rec["_prims"] = self._cur_svg["prims"]
            rec["_paths"] = self._cur_svg["paths"]
            self.svgs.append(rec)
            self._cur_svg = None
        elif t == "p" and self._in_p:
            self.paragraphs_strong_counts.append(self._cur_p_strongs)
            self._in_p = False
        elif t == "pre" and self._in_pre:
            self.pre_code_blocks.append("".join(self._cur_pre))
            self._in_pre = False
        elif t == "script":
            if self._in_ld_json:
                self.ld_json_blocks.append("".join(self._cur_ld).strip())
                self._in_ld_json = False
            if self._skip_text_depth > 0:
                self._skip_text_depth -= 1
        elif t in ("style", "noscript", "template") and self._skip_text_depth > 0:
            self._skip_text_depth -= 1

    def handle_data(self, data: str):
        if self.in_title:
            self.title_parts.append(data)
        if self.in_h1:
            self._cur_h1.append(data)
        if self._cur_heading_lvl:
            self._cur_heading.append(data)
        if self._cur_a is not None:
            self._cur_a_text.append(data)
        if self._in_btn:
            self._cur_btn.append(data)
        if self._in_ld_json:
            self._cur_ld.append(data)
        if self._in_pre:
            self._cur_pre.append(data)
        if self.in_body and self._skip_text_depth == 0 and self._cur_svg is None:
            self.body_text_parts.append(data)
            if self.in_main > 0:
                self.main_text_parts.append(data)
            if self.in_footer > 0:
                self.footer_text_parts.append(data)


def tokenize_keywords(text: str) -> list[str]:
    words = re.sub(r"[^\w\s]+", " ", (text or "").lower(), flags=re.UNICODE).split()
    seen = []
    for w in words:
        if len(w) > 2 and w not in STOPWORDS and w not in seen:
            seen.append(w)
    return seen


def jaccard_sim(a: list[str], b: list[str]) -> float:
    if not a or not b:
        return 0.0
    sa, sb = set(a), set(b)
    return len(sa & sb) / len(sa | sb)


def is_title_case_heading(txt: str) -> bool:
    """Detect English Title Case ('Every Word Starts With A Capital') on non-English pages."""
    words = [w for w in re.findall(r"[^\W\d_]{3,}", txt, flags=re.UNICODE) if not w.isupper()]
    if len(words) < 4:
        return False
    cap = sum(1 for w in words if w[0].isupper())
    return (cap / len(words)) >= 0.78


def compute_sentence_burstiness(text: str) -> tuple[float | None, int]:
    """Return (CV = stdev/mean, sentence_count) across prose sentences of 4..65 words."""
    raw_sents = re.split(r"[.!?…]+(?:\s+|$)", text)
    lengths = []
    for s in raw_sents:
        wc = len(re.findall(r"\b\w+\b", s, flags=re.UNICODE))
        if 4 <= wc <= 65:
            lengths.append(wc)
    if len(lengths) < 12:
        return None, len(lengths)
    mean = sum(lengths) / len(lengths)
    if mean <= 0:
        return None, len(lengths)
    var = sum((x - mean) ** 2 for x in lengths) / len(lengths)
    return round(math.sqrt(var) / mean, 2), len(lengths)


def parse_raster_dimensions(raw: bytes) -> tuple[int, int]:
    """Extract (width, height) from PNG, JPEG, or WebP headers without external libraries."""
    try:
        if len(raw) >= 24 and raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[12:16] == b"IHDR":
            w, h = struct.unpack_from(">II", raw, 16)
            return int(w), int(h)
        if len(raw) >= 30 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            chunk = raw[12:16]
            if chunk == b"VP8X" and len(raw) >= 30:
                w = 1 + int.from_bytes(raw[24:27], "little")
                h = 1 + int.from_bytes(raw[27:30], "little")
                return w, h
            if chunk == b"VP8 " and len(raw) >= 30:
                w, h = struct.unpack_from("<HH", raw, 26)
                return w & 0x3FFF, h & 0x3FFF
            if chunk == b"VP8L" and len(raw) >= 25 and raw[20] == 0x2F:
                bits = struct.unpack_from("<I", raw, 21)[0]
                w = (bits & 0x3FFF) + 1
                h = ((bits >> 14) & 0x3FFF) + 1
                return w, h
        if len(raw) > 12 and raw[:2] == b"\xff\xd8":
            pos = 2
            sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
            while pos + 9 < len(raw):
                if raw[pos] != 0xFF:
                    pos += 1
                    continue
                while pos < len(raw) and raw[pos] == 0xFF:
                    pos += 1
                if pos >= len(raw):
                    break
                marker = raw[pos]
                pos += 1
                if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                    continue
                if pos + 2 > len(raw):
                    break
                seg_len = struct.unpack_from(">H", raw, pos)[0]
                if marker in sof_markers and pos + 7 <= len(raw):
                    h, w = struct.unpack_from(">HH", raw, pos + 3)
                    return int(w), int(h)
                pos += seg_len
    except Exception:
        pass
    return 0, 0


def inspect_image_bytes(raw: bytes) -> dict:
    """100% Read-Only binary inspector for JPEG, WebP, PNG, AVIF: magic bytes, dims, EXIF, XMP, C2PA & AI markers."""
    if not raw:
        return {"empty": True, "magic_mismatch": False, "status": "EMPTY_0_BYTES", "width": 0, "height": 0}

    is_mp4 = len(raw) > 12 and raw[4:8] == b"ftyp" and raw[8:12] in (b"isom", b"mp42", b"mp41", b"MSNV")
    is_html = raw[:64].lstrip().lower().startswith((b"<!doctype html", b"<html"))
    img_w, img_h = parse_raster_dimensions(raw)

    latin = raw.decode("latin1", errors="ignore")
    ai_hits = [label for label, rx in AI_META_PATTERNS if rx.search(latin)]
    has_c2pa = bool(re.search(r"urn:c2pa|c2pa\.actions|jumb", latin, re.I))
    has_xmp = ("<x:xmpmeta" in latin) or ("ns.adobe.com/xap/1.0/" in latin)

    tiff_start = -1
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        pos = 12
        while pos + 8 <= len(raw):
            fcc = raw[pos:pos + 4]
            sz = struct.unpack_from("<I", raw, pos + 4)[0]
            if fcc == b"EXIF":
                tiff_start = pos + 14 if raw[pos + 8:pos + 14] == b"Exif\x00\x00" else pos + 8
                break
            pos += 8 + sz + (sz % 2)
    elif raw[:2] == b"\xff\xd8":
        pos = 2
        while pos + 4 < len(raw) and raw[pos] == 0xFF:
            marker = raw[pos + 1]
            if marker in (0xDA, 0xD9):
                break
            length = struct.unpack_from(">H", raw, pos + 2)[0]
            if marker == 0xE1 and raw[pos + 4:pos + 10] == b"Exif\x00\x00":
                tiff_start = pos + 10
                break
            pos += 2 + length
    elif raw[:8] == b"\x89PNG\r\n\x1a\n":
        pos = 8
        while pos + 12 <= len(raw):
            length = struct.unpack_from(">I", raw, pos)[0]
            ctype = raw[pos + 4:pos + 8]
            if ctype == b"eXIf":
                tiff_start = pos + 8
                break
            pos += 12 + length

    tags: dict = {}
    if 0 <= tiff_start <= len(raw) - 8:
        bo = raw[tiff_start:tiff_start + 2]
        if bo in (b"II", b"MM"):
            endian = "<" if bo == b"II" else ">"

            def read_ifd(rel_off: int, depth: int = 0):
                if depth > 2:
                    return
                dp = tiff_start + rel_off
                if dp + 2 > len(raw):
                    return
                cnt = struct.unpack_from(endian + "H", raw, dp)[0]
                for i in range(min(cnt, 64)):
                    ep = dp + 2 + i * 12
                    if ep + 12 > len(raw):
                        break
                    tag, tp, num = struct.unpack_from(endian + "HHI", raw, ep)
                    unit = 2 if tp == 3 else (4 if tp == 4 else 1)
                    byte_len = num * unit
                    vo = ep + 8 if byte_len <= 4 else tiff_start + struct.unpack_from(endian + "I", raw, ep + 8)[0]
                    if vo < 0 or vo >= len(raw):
                        continue
                    if tp == 2 and vo + num <= len(raw):
                        tags[tag] = raw[vo:vo + num].decode("utf-8", errors="replace").rstrip("\x00").strip()
                    elif tag in (0x9C9B, 0x9C9E):
                        chunk = raw[vo:min(len(raw), vo + num)]
                        tags[tag] = chunk.decode("utf-16le", errors="ignore").rstrip("\x00").strip()
                    elif tag == 0x8769:
                        sub_off = struct.unpack_from(endian + "I", raw, ep + 8)[0]
                        read_ifd(sub_off, depth + 1)
                    elif tag == 0x8825:
                        tags["has_gps"] = True

            first_ifd = struct.unpack_from(endian + "I", raw, tiff_start + 4)[0]
            read_ifd(first_ifd)

    has_any_meta = bool(tags) or has_xmp or has_c2pa
    status = "AI_NEURAL" if ai_hits else ("HAS_META" if has_any_meta else "NO_META")
    camera = " ".join(x for x in (tags.get(0x010F, ""), tags.get(0x0110, "")) if x).strip()
    software = tags.get(0x0131, "") or ("XMP" if has_xmp else "")
    artist = tags.get(0x013B, "")
    copyright_str = tags.get(0x8298, "")
    dt_orig = tags.get(0x9003, "") or tags.get(0x0132, "")
    tz = tags.get(0x9010, "")
    desc = tags.get(0x010E, "") or tags.get(0x9C9B, "")
    broken_ascii = "???" in f"{desc} {artist} {copyright_str} {software}"

    return {
        "empty": False,
        "is_mp4_disguised": is_mp4,
        "is_html_soft200": is_html,
        "size_kb": round(len(raw) / 1024, 1),
        "width": img_w,
        "height": img_h,
        "is_raw_ai_dims": (img_w, img_h) in AI_RAW_GEN_DIMENSIONS,
        "status": status,
        "camera": camera or "-",
        "software": software or "-",
        "artist": artist or "-",
        "copyright": copyright_str or "-",
        "date_tz": f"{dt_orig} {tz}".strip() or "-",
        "description": desc[:90] if desc else "-",
        "has_gps": bool(tags.get("has_gps")),
        "has_c2pa": has_c2pa,
        "broken_ascii": broken_ascii,
        "ai_markers": ai_hits,
    }


def parse_ico_sizes(raw: bytes) -> list[tuple[int, int]]:
    if len(raw) < 6:
        return []
    reserved, itype, count = struct.unpack_from("<HHH", raw, 0)
    if reserved != 0 or itype != 1 or count > 32:
        return []
    sizes = []
    for i in range(count):
        off = 6 + i * 16
        if off + 16 > len(raw):
            break
        w = raw[off] or 256
        h = raw[off + 1] or 256
        sizes.append((w, h))
    return sizes


class AuditCollector:
    def __init__(self, target_url: str):
        parsed = urllib.parse.urlparse(target_url if "://" in target_url else f"https://{target_url}")
        self.scheme = parsed.scheme or "https"
        self.host = parsed.hostname or ""
        self.port = parsed.port
        self.apex_host = self.host[4:] if self.host.startswith("www.") else self.host
        default_port = (self.scheme == "http" and self.port == 80) or (self.scheme == "https" and self.port == 443)
        self.netloc = f"{self.host}:{self.port}" if (self.port and not default_port) else self.host
        self.origin = f"{self.scheme}://{self.netloc}"
        self.is_local = self.host in ("localhost", "127.0.0.1", "::1") or self.host.endswith(".localhost")
        self.detected_cms = "Custom / Static HTML"
        self.findings: list[dict] = []
        self.exif_records: list[dict] = []
        self.title_overlap_pairs: list[dict] = []
        self.anti_ai_pages: list[dict] = []
        self.viewport_results: dict = {}
        self.crawled_pages: dict[str, dict] = {}

    def add(
        self,
        section: str,
        prio: str,
        status: str,
        title: str,
        evidence: str,
        why: str = "",
        fix: str = "",
        dod: str = "",
        urls: list[str] | None = None,
    ):
        self.findings.append({
            "section": section,
            "prio": prio,          # P0 | P1 | P2
            "status": status,      # OK | FAIL | WARN | INFO | MANUAL
            "title": title,
            "evidence": evidence,
            "why": why,
            "fix": fix,
            "dod": dod,
            "urls": urls or [],
        })


def detect_cms_signature(raw_html: str, headers: dict) -> str:
    low = raw_html.lower()
    powered = (headers.get("x-powered-by", "") + " " + headers.get("server", "")).lower()
    if "/wp-content/" in low or "/wp-includes/" in low or 'name="generator" content="wordpress' in low:
        return "WordPress"
    if 'content="joomla' in low or "/media/system/js/" in low:
        return "Joomla"
    if "cdn.shopify.com" in low or "shopify.theme" in low:
        return "Shopify"
    if "data-wf-site=" in low or "webflow" in low and "w-nav" in low:
        return "Webflow"
    if "/_next/static/" in low or "__next_data__" in low:
        return "Next.js"
    if 'name="generator" content="astro' in low:
        return "Astro / Static Framework"
    if "drupal" in low or "x-drupal-cache" in headers:
        return "Drupal"
    if "php" in powered:
        return "PHP / Custom CMS"
    return "Static / Custom Web Stack"


def run_audit(args) -> AuditCollector:
    ac = AuditCollector(args.url)
    host = ac.host
    apex = ac.apex_host
    origin = ac.origin

    print(f"[1/5] Checking DNS, SSL/TLS, canonical redirects, and security headers for {origin} ...")
    # --- DNS & Mail DNS (Sections 10 & 11) ---
    sec10 = "10. Server, DNS, SSL & Deployment"
    sec11 = "11. Domain Email DNS & Contact Address Health"
    if ac.is_local:
        ac.add(sec10, "P2", "INFO",
               "Public DNS, SSL/TLS & www-host redirects skipped on local loopback target",
               f"Local development/staging origin `{origin}` detected — public DNS/SSL/www checks apply when auditing a public domain.")
        # Still verify /index.html deduplication on local servers
        idx_hops = trace_redirects(f"{origin}/index.html")
        if not (
            (len(idx_hops) == 2 and idx_hops[0]["status"] in (301, 308) and idx_hops[-1]["url"].rstrip("/") == origin.rstrip("/") and idx_hops[-1]["status"] == 200)
            or (len(idx_hops) == 1 and idx_hops[0]["status"] in (404, 410))
        ):
            chain_str = " -> ".join(f"{h['status']} {h['url']}" for h in idx_hops)
            ac.add(sec10, "P0", "FAIL",
                   "/index.html duplicate homepage check",
                   f"/index.html deduplication: {chain_str}",
                   "A live `200 OK` duplicate at `/index.html` splits PageRank.",
                   "Configure `/index.html` -> `/` 301 redirect or return 404.",
                   "`/index.html` either 301-redirects to `/` or returns `404`.")
        else:
            ac.add(sec10, "P0", "OK",
                   "Zero /index.html duplicate homepage",
                   "`/index.html` returns 404 or 301-redirects cleanly to `/`.")
    else:
        dns_a = doh_resolve(host, "A")
        dns_ns = doh_resolve(apex, "NS")
        a_ips = [ans.get("data") for ans in dns_a.get("Answer", []) if ans.get("type") == 1]
        ns_list = [ans.get("data", "").rstrip(".") for ans in dns_ns.get("Answer", []) if ans.get("type") == 2]
        dns_double = doh_resolve(f"{apex}.{apex}", "A")
        double_ips = [ans.get("data") for ans in dns_double.get("Answer", []) if ans.get("type") == 1]

        if dns_a.get("Status") == 0 and a_ips:
            ac.add(sec10, "P0", "OK",
                   "Authoritative DNS resolution & nameservers",
                   f"A records: {', '.join(a_ips)} | NS: {', '.join(ns_list) or '-'}")
        else:
            ac.add(sec10, "P0", "FAIL",
                   "Authoritative DNS resolution & nameservers",
                   f"DNS failure Status={dns_a.get('Status')}, A={a_ips}, NS={ns_list}",
                   "Unhealthy DNS zones or mismatched nameserver delegations cause intermittent outages and immediate Googlebot crawl failures.",
                   "Verify nameserver delegation at your domain registrar and ensure an active DNS zone exists on your DNS host without SERVFAIL/REFUSED responses.",
                   "Public resolvers (8.8.8.8 and 1.1.1.1) consistently return the production server A/AAAA records.")

        if double_ips:
            ac.add(sec10, "P0", "WARN",
                   "Duplicated apex domain check in DNS zone (domain.tld.domain.tld)",
                   f"{apex}.{apex} resolved to {double_ips} (indicates either wildcard DNS or accidental duplicated domain suffix in DNS panel entries).",
                   "Many hosting DNS panels automatically append the domain name when a trailing dot is omitted, breaking mail/DKIM/verification records into domain.com.domain.com.",
                   "Inspect your DNS zone table (Cloudflare / cPanel / VPS DNS manager): replace full domain names in relative host fields with relative labels ('@', 'www', 'mail', '_dmarc', 'default._domainkey') or add a trailing dot.",
                   "No unintended records exist under <domain>.<domain>.")
        else:
            ac.add(sec10, "P0", "OK",
                   "No duplicated apex domain suffix in DNS zone",
                   f"{apex}.{apex} returns NXDOMAIN as expected.")

        # External Email DNS checks (Section 11 — zero credentials required)
        mx_res = doh_resolve(apex, "MX")
        mx_records = [ans.get("data", "") for ans in mx_res.get("Answer", []) if ans.get("type") == 15]
        txt_res = doh_resolve(apex, "TXT")
        txt_records = [ans.get("data", "").strip('"') for ans in txt_res.get("Answer", []) if ans.get("type") == 16]
        spf_list = [t for t in txt_records if t.lower().lstrip().startswith("v=spf1")]
        dmarc_res = doh_resolve(f"_dmarc.{apex}", "TXT")
        dmarc_list = [ans.get("data", "").strip('"') for ans in dmarc_res.get("Answer", []) if "v=dmarc1" in ans.get("data", "").lower()]

        dkim_found = []
        for sel in ("default", "google", "mail", "selector1", "selector2", "s1", "dkim", "k1", "mandrill", "resend"):
            dk = doh_resolve(f"{sel}._domainkey.{apex}", "TXT")
            for ans in dk.get("Answer", []):
                val = ans.get("data", "").strip('"').replace('" "', "")
                if "p=" in val:
                    dkim_found.append((sel, len(val)))

        # Verify that primary MX target host actually resolves to an IP (not dead/NXDOMAIN)
        mx_host_dead = []
        if mx_records:
            first_mx_parts = mx_records[0].split()
            mx_target = first_mx_parts[-1].rstrip(".") if first_mx_parts else ""
            if mx_target and mx_target != ".":
                mx_a = doh_resolve(mx_target, "A")
                mx_aaaa = doh_resolve(mx_target, "AAAA")
                if not mx_a.get("Answer") and not mx_aaaa.get("Answer"):
                    mx_host_dead.append(f"MX target '{mx_target}' has no A/AAAA DNS record")

        spf_errors = []
        if len(spf_list) > 1:
            spf_errors.append(f"Multiple v=spf1 records ({len(spf_list)}) cause permanent SPF PermError")
        if any("+all" in s.lower() for s in spf_list):
            spf_errors.append("SPF contains '+all' (allows anyone on the internet to spoof your domain!)")

        mail_missing = []
        if not mx_records:
            mail_missing.append("MX")
        if not spf_list:
            mail_missing.append("SPF (v=spf1)")
        if not dmarc_list:
            mail_missing.append("DMARC (_dmarc)")
        if not dkim_found:
            mail_missing.append("DKIM (common selectors)")

        if not mail_missing and not mx_host_dead and not spf_errors:
            ac.add(sec11, "P0", "OK",
                   "Public email authentication DNS (MX host resolution, single SPF, DKIM, DMARC)",
                   f"MX: {mx_records[0]} | SPF: {spf_list[0][:70]} | DMARC: {dmarc_list[0][:60]} | DKIM selectors: {[s for s, _ in dkim_found]}")
        else:
            is_hard_fail = bool(mx_host_dead or spf_errors or "MX" in mail_missing or "SPF (v=spf1)" in mail_missing)
            ac.add(sec11, "P0" if is_hard_fail else "P1", "FAIL" if is_hard_fail else "WARN",
                   "Public email authentication DNS (MX, single SPF, DKIM, DMARC)",
                   f"Missing/undetected: {mail_missing or 'none'} | SPF errors: {spf_errors or 'none'} | MX host errors: {mx_host_dead or 'none'}",
                   "Broken MX targets, duplicate `v=spf1` records (`PermError`), or missing SPF/DKIM/DMARC records cause Gmail/Outlook to reject contact-form emails (550-5.7.26) or allow domain spoofing.",
                   "Publish valid `MX` records pointing to a resolvable mail host, merge SPF into **one** `TXT v=spf1 ... ~all` record, configure 2048-bit `DKIM`, and add `TXT _dmarc` (`v=DMARC1; p=none;` or `quarantine`/`reject`).",
                   "MX, single SPF, DKIM, and DMARC resolve cleanly on public DNS (8.8.8.8 / 1.1.1.1).")

        # SSL check
        ssl_info = inspect_ssl_cert(host)
        if ssl_info["valid"] and ssl_info["days_left"] >= 14:
            ac.add(sec10, "P0", "OK",
                   "HTTPS SSL/TLS certificate validity & expiration window",
                   f"Issuer: {ssl_info['issuer']} | Valid for {ssl_info['days_left']} more days (until {ssl_info['not_after']})")
        else:
            ac.add(sec10, "P0", "FAIL",
                   "HTTPS SSL/TLS certificate validity & expiration window",
                   f"SSL issue: valid={ssl_info['valid']}, days_left={ssl_info['days_left']}, error={ssl_info['error']}",
                   "Expired, self-signed, or hostname-mismatched certificates trigger full-screen browser security warnings and halt search indexing.",
                   "Renew or issue a valid SSL/TLS certificate covering both apex and www, ensure `/.well-known/acme-challenge/` is excluded from rewrite rules / symlink blocks so automated renewal succeeds, and reload your web server.",
                   "HTTPS loads cleanly with a trusted certificate and >14 days remaining validity.")

        # Redirects: http, www/non-www, and /index.html deduplication
        alt_host = apex if host.startswith("www.") else f"www.{apex}"
        redirect_checks = [
            (f"http://{host}/", f"{origin}/", "http -> https", False),
            (f"https://{alt_host}/", f"{origin}/", f"{alt_host} -> {host}", False),
            (f"{origin}/index.html", f"{origin}/", "/index.html deduplication", True),
        ]
        bad_redirects = []
        for src_u, expected_u, label, allow_404 in redirect_checks:
            hops = trace_redirects(src_u)
            if len(hops) == 2 and hops[0]["status"] in (301, 308) and hops[-1]["url"].rstrip("/") == expected_u.rstrip("/") and hops[-1]["status"] == 200:
                continue
            # On dynamic CMS stacks (WordPress, Next.js, Shopify, etc.), /index.html returning 404/410 is clean & non-duplicated
            if allow_404 and len(hops) == 1 and hops[0]["status"] in (404, 410):
                continue
            chain_str = " -> ".join(f"{h['status']} {h['url']}" for h in hops)
            bad_redirects.append(f"{label}: {chain_str}")

        if not bad_redirects:
            ac.add(sec10, "P0", "OK",
                   "Single-hop 301/308 canonical redirects (HTTP, www/non-www) & zero /index.html duplicate",
                   "Protocol/host variants redirect in 1 permanent hop to HTTPS, and /index.html does not expose a duplicate 200 OK homepage.")
        else:
            ac.add(sec10, "P0", "FAIL",
                   "Single-hop 301/308 canonical redirects (HTTP, www/non-www) or live /index.html duplicate",
                   " ; ".join(bad_redirects),
                   "Multi-hop redirect chains, 302 temporary redirects, or a live `200 OK` duplicate at `/index.html` split PageRank and cause duplicate-host indexing in Google.",
                   "Configure direct 1-hop permanent 301/308 redirects for `http://` -> `https://` and `www` <-> non-`www` (plus `/index.html` -> `/` on static servers where `/index.html` would otherwise return `200 OK`).",
                   "Every non-canonical protocol/host variant redirects in 1 permanent hop, and `/index.html` either 301-redirects to `/` or returns `404`.")

    # Root response headers & CMS auto-detection
    home_resp = http_fetch(f"{origin}/")
    hdrs = home_resp["headers"]
    home_html_preview = home_resp["body"].decode("utf-8", errors="ignore")[:120_000]
    ac.detected_cms = detect_cms_signature(home_html_preview, hdrs)

    missing_sec_hdrs = []
    if "strict-transport-security" not in hdrs:
        missing_sec_hdrs.append("Strict-Transport-Security (HSTS)")
    if "nosniff" not in hdrs.get("x-content-type-options", "").lower():
        missing_sec_hdrs.append("X-Content-Type-Options: nosniff")
    if "referrer-policy" not in hdrs:
        missing_sec_hdrs.append("Referrer-Policy")

    if not missing_sec_hdrs:
        ac.add(sec10, "P1", "OK",
               "HTTP security response headers (HSTS, X-Content-Type-Options, Referrer-Policy)",
               f"HSTS={hdrs.get('strict-transport-security')[:40]} | nosniff=OK | Referrer-Policy={hdrs.get('referrer-policy')}")
    else:
        ac.add(sec10, "P1", "FAIL",
               "HTTP security response headers (HSTS, X-Content-Type-Options, Referrer-Policy)",
               f"Missing headers: {', '.join(missing_sec_hdrs)}",
               "Missing baseline HTTP security headers expose visitors to protocol downgrade attacks, MIME-sniffing exploits, and full URL leakage in cross-origin referrers.",
               "Add `Strict-Transport-Security: max-age=31536000; includeSubDomains`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: strict-origin-when-cross-origin` in Nginx, Apache `.htaccess`, Cloudflare Transform Rules, or `vercel.json` / `netlify.toml`.",
               "`curl -sI https://<domain>/` returns all three security headers.")

    # Sensitive path & directory-listing exposure probes
    exposed_paths = []
    for probe_p in ("/.env", "/.git/HEAD", "/data/leads.jsonl", "/wp-config.php.bak"):
        pr = http_fetch(f"{origin}{probe_p}", follow_redirects=False, timeout=7.0, max_bytes=4096)
        txt_p = pr["body"].decode("utf-8", errors="ignore")
        if pr["status"] == 200 and txt_p and not txt_p.lstrip().lower().startswith(("<!doctype html", "<html")):
            exposed_paths.append(f"{probe_p} (HTTP 200!)")

    # WordPress public username enumeration probe (/wp-json/wp/v2/users)
    if ac.detected_cms == "WordPress":
        wp_u = http_fetch(f"{origin}/wp-json/wp/v2/users", follow_redirects=False, timeout=7.0, max_bytes=32_768)
        if wp_u["status"] == 200 and "application/json" in wp_u["headers"].get("content-type", "").lower():
            try:
                u_arr = json.loads(wp_u["body"].decode("utf-8", errors="ignore"))
                if isinstance(u_arr, list) and u_arr and isinstance(u_arr[0], dict) and "slug" in u_arr[0]:
                    ac.add("2. Forms, Modals & Data Security", "P2", "WARN",
                           "WordPress REST API publicly enumerates user account slugs (/wp-json/wp/v2/users)",
                           f"/wp-json/wp/v2/users returned HTTP 200 exposing {len(u_arr)} user account slug(s).",
                           "Publicly enumerating WordPress author/admin usernames gives brute-force bots half of the login credentials.",
                           "Restrict unauthenticated `/wp-json/wp/v2/users` access via your security plugin / `rest_endpoints` filter and enforce 2FA on admin accounts.",
                           "Unauthenticated requests to `/wp-json/wp/v2/users` return `401/403` instead of a user list.")
            except Exception:
                pass
    dir_listings = []
    for dp_probe in ("/assets/", "/images/", "/uploads/", "/wp-content/uploads/"):
        dr = http_fetch(f"{origin}{dp_probe}", follow_redirects=False, timeout=6.0, max_bytes=8192)
        dtxt = dr["body"].decode("utf-8", errors="ignore")
        if dr["status"] == 200 and "<title>index of /" in dtxt.lower():
            dir_listings.append(dp_probe)
    if dir_listings:
        ac.add(sec10, "P1", "FAIL",
               "Public directory indexing disabled ('Index of /')",
               f"Open directory listings exposed on: {', '.join(dir_listings)}",
               "Exposed 'Index of /' directory listings allow scrapers and attackers to enumerate every uploaded media file and internal asset.",
               "Disable directory indexing (`Options -Indexes` in Apache `.htaccess` or `autoindex off;` in Nginx).",
               "Asset and upload folders return `403/404` instead of 'Index of /' listings.")
    if exposed_paths:
        ac.add("2. Forms, Modals & Data Security", "P0", "FAIL",
               "Protection of sensitive server files (.env, .git, lead storage, config backups)",
               f"CRITICAL EXPOSURE: publicly readable paths {', '.join(exposed_paths)}",
               "Publicly accessible `.env`, `.git`, backup configs, or form submission logs leak credentials and personal user data (GDPR/security breach).",
               "Block access immediately in Nginx (`location ~ /\\.(?!well-known) { deny all; }`), Apache (`Require all denied`), or move secrets/submission storage outside the public webroot.",
               "Direct HTTP requests to `/.env`, `/.git/HEAD`, backup files, and `/data/*` return 403 or 404.")
    else:
        ac.add("2. Forms, Modals & Data Security", "P0", "OK",
               "Protection of sensitive server files (.env, .git, lead storage, config backups)",
               "Probed paths (`/.env`, `/.git/HEAD`, `/data/leads.jsonl`, `/wp-config.php.bak`) are properly blocked.")

    # 404 check (Section 8)
    nf_url = f"{origin}/__nonexistent_audit_404_probe__/"
    nf_resp = http_fetch(nf_url, follow_redirects=False)
    if nf_resp["status"] == 404:
        nf_dom = PageDOMParser()
        nf_dom.feed(nf_resp["body"].decode("utf-8", errors="ignore"))
        nf_robots = next((m.get("content", "") for m in nf_dom.metas if m.get("name", "").lower() == "robots"), "")
        nf_canon = [l.get("href") for l in nf_dom.links_head if "canonical" in l.get("rel", "").lower()]
        nf_hreflang = [l.get("href") for l in nf_dom.links_head if "alternate" in l.get("rel", "").lower() and l.get("hreflang")]
        issues_404 = []
        if "noindex" not in nf_robots.lower() and "noindex" not in nf_resp["headers"].get("x-robots-tag", "").lower():
            issues_404.append("missing meta/header noindex")
        if nf_canon:
            issues_404.append(f"unexpected canonical tag present ({nf_canon[0]})")
        if nf_hreflang:
            issues_404.append("unexpected hreflang tags present")
        if not issues_404:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "OK",
                   "Proper HTTP 404 response & clean 404 error template",
                   "Non-existent URLs return HTTP 404 with noindex and zero canonical/hreflang tags.")
        else:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "FAIL",
                   "404 error template meta & canonical hygiene",
                   f"HTTP 404 status returned, but 404 template has: {', '.join(issues_404)}",
                   "Canonical or hreflang tags on 404 pages send conflicting signals to search crawlers.",
                   "Update your `404` template (WordPress `404.php` / SEO plugin, Shopify `404.liquid`, Next.js `not-found`, Joomla error template, or static `404.html`) to output `<meta name=\"robots\" content=\"noindex, nofollow\">` and omit `<link rel=\"canonical\">` and `hreflang`.",
                   "404 responses return HTTP 404, include `noindex`, and contain no canonical or hreflang tags.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "True HTTP 404 status code on non-existent URLs (anti-Soft-404)",
               f"Probing {nf_url} returned HTTP {nf_resp['status']} (Location: {nf_resp['headers'].get('location', '-')}) instead of 404!",
               "Soft-404 pages (returning 200 OK or redirecting broken URLs to '/') waste crawl budget and pollute Google's index with junk URLs.",
               "Remove catch-all homepage redirects for missing URLs and configure a real HTTP 404 response (`ErrorDocument 404 /404.html` in Apache, `try_files $uri $uri/ =404;` in Nginx, or native CMS 404 routing).",
               "Any non-existent URL returns an actual HTTP 404 status code.")

    # --- robots.txt, llms.txt & Bot WAF Probes (Section 9) ---
    sec9 = "9. robots.txt, llms.txt & AI Crawlers"
    print("[2/5] Auditing robots.txt, llms.txt, and Googlebot / Bingbot / AI-search crawler access ...")
    rob_resp = http_fetch(f"{origin}/robots.txt", follow_redirects=False)
    rob_txt = rob_resp["body"].decode("utf-8", errors="replace") if rob_resp["status"] == 200 else ""
    disallowed_prefixes: list[str] = []
    if rob_resp["status"] != 200:
        ac.add(sec9, "P0", "FAIL",
               "Availability and baseline rules of /robots.txt",
               f"/robots.txt returned HTTP {rob_resp['status']}",
               "A missing or broken `/robots.txt` prevents crawlers from discovering your XML Sitemap and leaves internal utility routes exposed.",
               "Publish a clean `/robots.txt` returning `200 OK` (`text/plain`) with `Sitemap: https://<domain>/sitemap.xml` and `Disallow` rules only for non-public utility routes.",
               "`/robots.txt` returns HTTP 200 (`text/plain`) with an accurate `Sitemap:` directive.")
    else:
        blocks_all = bool(re.search(r"(?m)^Disallow:\s*/\s*$", rob_txt))
        has_own_sitemap = host.lower() in rob_txt.lower() and "sitemap:" in rob_txt.lower()
        foreign_sitemaps = [m.group(1) for m in re.finditer(r"(?mi)^Sitemap:\s*(\S+)", rob_txt) if host.lower() not in m.group(1).lower()]
        http_sitemaps = [m.group(1) for m in re.finditer(r"(?mi)^Sitemap:\s*(\S+)", rob_txt) if ac.scheme == "https" and m.group(1).lower().startswith("http://")]
        cur_ua = "*"
        for line in rob_txt.splitlines():
            clean_l = line.split("#", 1)[0].strip()
            if clean_l.lower().startswith("user-agent:"):
                cur_ua = clean_l.split(":", 1)[1].strip().lower()
            elif clean_l.lower().startswith("disallow:") and cur_ua in ("*", "googlebot"):
                dp = clean_l.split(":", 1)[1].strip()
                if dp and dp != "/":
                    disallowed_prefixes.append(dp)

        if blocks_all or not has_own_sitemap or foreign_sitemaps:
            ac.add(sec9, "P0", "FAIL",
                   "Production /robots.txt crawl rules & Sitemap domain match",
                   f"Global Disallow:/ = {blocks_all} | Own Sitemap declared = {has_own_sitemap} | Foreign Sitemaps = {foreign_sitemaps}",
                   "A leftover `Disallow: /` completely deindexes the site, while missing or foreign `Sitemap:` URLs point crawlers to the wrong domain.",
                   "Remove global `Disallow: /` on production and declare `Sitemap: https://<your-domain>/sitemap.xml` with zero staging or old-template domains.",
                   "`/robots.txt` permits crawling and references only the canonical domain's XML sitemap.")
        elif http_sitemaps:
            ac.add(sec9, "P1", "FAIL",
                   "Non-HTTPS `http://` Sitemap URL declared in /robots.txt",
                   f"Sitemap directive uses insecure http:// instead of https://: {http_sitemaps}",
                   "Declaring an `http://` Sitemap URL on an HTTPS site forces extra redirect hops for crawlers and often signals a misconfigured CMS Site Address (`WordPress Settings -> General`).",
                   "Update your CMS site URL settings to `https://` and ensure `/robots.txt` declares `Sitemap: https://<domain>/...`.",
                   "`/robots.txt` declares an `https://` Sitemap URL matching the canonical origin.")
        else:
            ac.add(sec9, "P0", "OK",
                   "Availability and baseline rules of /robots.txt",
                   "200 OK, canonical HTTPS own-domain Sitemap declared, no global Disallow block.")

        ai_bots_mentioned = [b for b in ("OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot") if b.lower() in rob_txt.lower()]
        has_content_signal = "content-signal" in rob_txt.lower()
        if len(ai_bots_mentioned) >= 2:
            ac.add(sec9, "P1", "OK",
                   "AI search citation bot rules & Content-Signal policy in robots.txt",
                   f"Explicitly listed AI bots: {', '.join(ai_bots_mentioned)} | Content-Signal present: {'yes' if has_content_signal else 'no'}")
        else:
            ac.add(sec9, "P1", "WARN",
                   "Explicit AI search citation bot rules & Content-Signal in robots.txt",
                   f"Explicit AI bots listed: {ai_bots_mentioned or 'none'} | Content-Signal: {'present' if has_content_signal else 'absent'}",
                   "Explicitly permitting AI search crawlers (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`, `Applebot`) while blocking aggressive junk scrapers (`Bytespider`, `MJ12bot`, `BLEXBot`) protects server resources without losing ChatGPT/Perplexity citations.",
                   "Add explicit `Allow: /` blocks for AI citation bots (and optional `Content-Signal` directive) in `/robots.txt`.",
                   "AI search citation crawlers are explicitly permitted in `/robots.txt`.")

    # llms.txt & llms-full.txt
    llms_results = []
    llms_bad = []
    for lp in ("/llms.txt", "/llms-full.txt"):
        lr = http_fetch(f"{origin}{lp}", follow_redirects=False)
        ct = lr["headers"].get("content-type", "")
        body_s = lr["body"].decode("utf-8", errors="ignore")
        if lr["status"] == 200 and "text/plain" in ct.lower() and not body_s.lstrip().lower().startswith(("<!doctype html", "<html")):
            llms_results.append(f"{lp}: 200 OK ({len(body_s)} chars)")
        else:
            llms_bad.append(f"{lp} -> HTTP {lr['status']} (Content-Type: {ct or '-'})")

    if not llms_bad:
        ac.add(sec9, "P1", "OK",
               "Presence and plain-text delivery of /llms.txt & /llms-full.txt",
               " ; ".join(llms_results))
    elif llms_results:
        ac.add(sec9, "P1", "WARN",
               "Partial /llms.txt & /llms-full.txt coverage",
               f"Live: {', '.join(llms_results)} | Missing/invalid: {', '.join(llms_bad)}",
               "`/llms.txt` and `/llms-full.txt` provide structured entity and page summaries for LLM retrieval agents.",
               "Publish the missing `/llms-full.txt` (or `/llms.txt`) at the webroot with `Content-Type: text/plain; charset=utf-8`.",
               "Both `/llms.txt` and `/llms-full.txt` return `200 OK` (`text/plain`).")
    else:
        ac.add(sec9, "P1", "WARN",
               "Presence and plain-text delivery of /llms.txt & /llms-full.txt",
               " ; ".join(llms_bad),
               "`/llms.txt` helps AI answer engines (ChatGPT, Claude, Perplexity) quickly map your brand entity, core offerings, and canonical URLs without HTML noise.",
               "Add a clean `/llms.txt` (concise entity & key-page index) and optional `/llms-full.txt` served as `text/plain; charset=utf-8` (via static webroot file, WordPress plugin, or SSG output format).",
               "`https://<domain>/llms.txt` returns `200 OK` (`text/plain`) without falling back to an HTML page.")

    # Bot User-Agent WAF check (Section 8)
    waf_blocks = []
    for bot_name, bot_ua, test_path in [
        ("Googlebot", GOOGLEBOT_UA, "/"),
        ("Googlebot (sitemap)", GOOGLEBOT_UA, "/sitemap.xml"),
        ("Bingbot", BINGBOT_UA, "/robots.txt"),
        ("OAI-SearchBot", OAI_UA, "/robots.txt"),
    ]:
        br = http_fetch(f"{origin}{test_path}", ua=bot_ua, timeout=10.0)
        btxt = br["body"].decode("utf-8", errors="ignore")[:2000]
        if br["status"] in (401, 403, 429, 503) or WAF_CHALLENGE_RX.search(btxt):
            waf_blocks.append(f"{bot_name} on {test_path} -> HTTP {br['status']} (WAF/Bot Challenge)")

    if not waf_blocks:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "OK",
               "Unobstructed access for Googlebot, Bingbot & OAI-SearchBot (zero WAF challenges)",
               "Direct requests with search and AI crawler User-Agents receive clean 200 OK responses.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "WAF / Anti-Bot challenge blocking search or AI crawlers",
               " ; ".join(waf_blocks),
               "Over-aggressive Cloudflare Bot Fight Mode or hosting WAF JS-challenges silently return 403/503 or fake-200 interstitials ('Just a moment...') to crawlers, causing deindexing.",
               "Exempt verified search & AI crawlers and `/robots.txt`, `/sitemap.xml`, `/llms.txt` from JS/CAPTCHA bot challenges in Cloudflare Security / WAF settings.",
               "Requests with Googlebot, Bingbot, and OAI-SearchBot User-Agents receive clean HTML/XML (`200 OK`).")

    # --- Sitemap & Full Crawl ---
    print("[3/5] Parsing sitemap.xml, crawling pages, and running Anti-AI text/formatting/code forensics ...")
    sm_urls: list[str] = []
    sm_lastmods: list[str] = []
    sm_resp = http_fetch(f"{origin}/sitemap.xml")
    if sm_resp["status"] != 200:
        # Also probe WordPress core /wp-sitemap.xml or /sitemap_index.xml fallback
        for alt_sm in ("/sitemap_index.xml", "/wp-sitemap.xml"):
            ar = http_fetch(f"{origin}{alt_sm}")
            if ar["status"] == 200:
                sm_resp = ar
                break

    if sm_resp["status"] == 200:
        sm_ct = sm_resp["headers"].get("content-type", "")
        sm_xml = sm_resp["body"].decode("utf-8", errors="replace")
        locs = [m.group(1).strip() for m in re.finditer(r"<loc>\s*([^<\s]+)\s*</loc>", sm_xml)]
        if "<sitemapindex" in sm_xml.lower():
            for child_sm in locs[:10]:
                cr = http_fetch(child_sm)
                if cr["status"] == 200:
                    cxml = cr["body"].decode("utf-8", errors="replace")
                    sm_urls.extend(m.group(1).strip() for m in re.finditer(r"<loc>\s*([^<\s]+)\s*</loc>", cxml))
                    sm_lastmods.extend(m.group(1).strip() for m in re.finditer(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", cxml))
        else:
            sm_urls = locs
            sm_lastmods = [m.group(1).strip() for m in re.finditer(r"<lastmod>\s*([^<\s]+)\s*</lastmod>", sm_xml)]

        sm_issues = []
        if "xml" not in sm_ct.lower():
            sm_issues.append(f"unexpected Content-Type ({sm_ct})")
        if len(sm_lastmods) > 5 and len(set(sm_lastmods)) == 1:
            sm_issues.append(f"identical stamped <lastmod> ({sm_lastmods[0]}) across all {len(sm_lastmods)} URLs")
        if not sm_urls:
            sm_issues.append("0 <loc> URLs found in XML sitemap")
        http_sm_locs = [u for u in (locs + sm_urls) if ac.scheme == "https" and u.lower().startswith("http://")]
        if http_sm_locs:
            sm_issues.append(f"{len(http_sm_locs)} non-HTTPS http:// <loc> URL(s) inside XML sitemap (e.g. {http_sm_locs[0]})")

        if not sm_issues:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "OK",
                   "XML Sitemap availability, Content-Type & authentic per-page <lastmod>",
                   f"Found {len(sm_urls)} URLs | Content-Type: {sm_ct} | Unique <lastmod> dates: {len(set(sm_lastmods))}")
        else:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "FAIL",
                   "XML Sitemap structure or uniform stamped <lastmod> dates",
                   " ; ".join(sm_issues),
                   "Search engines ignore `<lastmod>` altogether when every URL shares a single build-time timestamp, and wrong MIME types break XML parsers.",
                   "Serve `sitemap.xml` as `application/xml` containing only canonical `200 OK` URLs and drive `<lastmod>` from each page's actual modification timestamp (CMS post modified date or Git file commit date).",
                   "`sitemap.xml` uses valid XML MIME headers and reflects genuine per-page modification dates.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "Missing or unreachable XML Sitemap (/sitemap.xml)",
               f"/sitemap.xml returned HTTP {sm_resp['status']}",
               "Without an XML sitemap, search engines discover deep or updated pages significantly slower.",
               "Enable XML sitemaps in your CMS (Yoast / Rank Math / WordPress core, Shopify/Webflow auto-sitemap, Next.js `sitemap.ts`, or Joomla SEO plugin) and declare it in `/robots.txt`.",
               "`/sitemap.xml` returns `200 OK` with canonical indexable URLs.")

    dedup_sm = list(dict.fromkeys(sm_urls))
    crawl_targets = dedup_sm[: args.max_pages] if dedup_sm else [f"{origin}/"]
    if f"{origin}/" not in crawl_targets and f"{origin}" not in crawl_targets:
        crawl_targets.insert(0, f"{origin}/")

    # Aggregate issue buckets across crawled pages
    non_200_in_sm = []
    noindex_leaks = []
    disallow_noindex_conflicts = []
    dup_heads = []
    bad_canonicals = []
    bad_titles = []
    bad_descs = []
    bad_h1s = []
    bad_jsonld = []
    breadcrumb_on_home = []
    missing_og = []
    pw_inputs = []
    prechecked_boxes = []
    empty_hrefs = []
    broken_fragment_links = []
    bare_social_links = []
    junk_anchors = []
    go_links_all: set[str] = set()
    go_missing_rel = []
    go_missing_blank = []
    go_bad_quotes = []
    imgs_missing_dims = []
    imgs_missing_alt = []
    lcp_lazy_pages = []
    svgs_missing_dims = []
    unicode_flag_pages = []
    placeholder_hits = []
    heading_glued_space_hits = []
    starter_cms_hits = []
    indexable_archive_pages = []
    pre_code_html_leaks = []
    strong_spam_pages = []
    thin_pages = []
    pages_with_lead_forms = []
    privacy_policy_links: set[str] = set()
    font_pct2b_hits = []
    pub_free_hits = []
    pref_source_subfolder_hits = []
    pwa_promised_without_manifest = []
    secret_leaks = []
    sameas_urls: set[str] = set()
    mailto_emails: collections.OrderedDict[str, str] = collections.OrderedDict()
    raster_assets: collections.OrderedDict[str, str] = collections.OrderedDict()
    incoming_main_links: collections.Counter[str] = collections.Counter()
    hreflang_map: dict[str, dict[str, str]] = {}

    # Section 7 Anti-AI buckets
    emdash_arrow_hits = []
    ai_list_format_hits = []
    raw_md_hits = []
    title_case_hits = []
    zw_unicode_hits = []
    low_burstiness_hits = []
    ai_cliche_hits = []
    zipf_stuffing_hits = []
    vibecode_hits = []
    visual_aislop_hits = []
    fomo_fake_hits = []
    ai_filename_hits = []
    stock_placeholder_img_hits = []
    code_drawn_svg_hits = []
    external_ref_urls: collections.OrderedDict[str, str] = collections.OrderedDict()
    fake_trustpilot_hits = []
    year_mismatch_hits = []

    old_names = [x.strip() for x in (args.old_names or "").split(",") if x.strip()]
    legal_slug_rx = re.compile(
        r"/(?:terms|privacy|cookie|contact|about|responsible|disclaimer|impressum|nota-prawna|legal|aml|kyc|404|site-map|refund|shipping)[^/]*(?:/|$|\.)",
        re.I,
    )

    for page_url in crawl_targets:
        pr = http_fetch(page_url, follow_redirects=False)
        p_path = urllib.parse.urlparse(page_url).path or "/"
        x_rob = pr["headers"].get("x-robots-tag", "")
        if pr["status"] != 200:
            non_200_in_sm.append(f"{p_path} (HTTP {pr['status']} -> {pr['headers'].get('location', '-')})")
            continue

        raw_html = pr["body"].decode("utf-8", errors="replace")
        dom = PageDOMParser()
        dom.feed(raw_html)

        title = " ".join("".join(dom.title_parts).split())
        meta_by_name = {m.get("name", "").lower(): m.get("content", "") for m in dom.metas if m.get("name")}
        meta_by_prop = {m.get("property", "").lower(): m.get("content", "") for m in dom.metas if m.get("property")}
        desc = meta_by_name.get("description", "").strip()
        m_robots = meta_by_name.get("robots", "")
        canon_links = [l.get("href", "").strip() for l in dom.links_head if "canonical" in l.get("rel", "").lower().split()]
        canon = canon_links[0] if canon_links else ""
        has_manifest = any("manifest" in l.get("rel", "").lower().split() for l in dom.links_head)
        has_apple_icon = any("apple-touch-icon" in l.get("rel", "").lower() for l in dom.links_head)
        has_theme_color = "theme-color" in meta_by_name
        page_lang = (dom.html_lang or "default").lower()

        is_noindex = ("noindex" in m_robots.lower()) or ("noindex" in x_rob.lower())
        if is_noindex and page_url in sm_urls:
            noindex_leaks.append(f"{p_path} (meta='{m_robots}', X-Robots='{x_rob}')")
        if is_noindex and any(p_path.startswith(dp) for dp in disallowed_prefixes):
            disallow_noindex_conflicts.append(p_path)

        if dom.head_count > 1:
            dup_heads.append(f"{p_path} (<head> x{dom.head_count})")

        if not canon or urllib.parse.urlparse(canon).hostname != host or canon.rstrip("/") != page_url.rstrip("/") or ((canon.endswith("/")) != (page_url.endswith("/")) and p_path != "/"):
            bad_canonicals.append(f"{p_path} -> canonical='{canon or 'missing'}'")

        hl_entries = {l.get("hreflang", "").lower(): l.get("href", "") for l in dom.links_head if "alternate" in l.get("rel", "").lower() and l.get("hreflang")}
        if hl_entries:
            hreflang_map[page_url] = hl_entries

        if not title or len(title) > 65:
            bad_titles.append(f"{p_path} ({len(title)} chars: '{title[:70]}')")
        if not desc or len(desc) > 160 or len(desc) < 50:
            bad_descs.append(f"{p_path} ({len(desc)} chars)")

        if len(dom.h1s) != 1 or not dom.h1s[0]:
            bad_h1s.append(f"{p_path} (H1 count={len(dom.h1s)})")

        og_img = meta_by_prop.get("og:image", "").strip()
        if not og_img or not meta_by_prop.get("og:title") or not meta_by_prop.get("og:description"):
            missing_og.append(p_path)
        elif re.search(r"\.(?:webp|jpe?g|png|avif)(?:\?|$)", og_img, re.I):
            full_og = urllib.parse.urljoin(page_url, og_img)
            if urllib.parse.urlparse(full_og).hostname == host:
                raster_assets.setdefault(full_og, f"og:image on {p_path}")

        for blk in dom.ld_json_blocks:
            if r"\"\"" in blk or r"\\u0026" in blk or re.search(r':\s*"\\"', blk):
                bad_jsonld.append(f"{p_path}: double-escaped quotes/entities in JSON-LD")
            try:
                parsed_ld = json.loads(blk)
                nodes = parsed_ld.get("@graph", [parsed_ld]) if isinstance(parsed_ld, dict) else (parsed_ld if isinstance(parsed_ld, list) else [])
                for node in nodes:
                    if not isinstance(node, dict):
                        continue
                    ntype = node.get("@type", "")
                    types = ntype if isinstance(ntype, list) else [ntype]
                    if "BreadcrumbList" in types and p_path == "/":
                        breadcrumb_on_home.append(p_path)
                    sa = node.get("sameAs", [])
                    if isinstance(sa, str):
                        sameas_urls.add(sa)
                    elif isinstance(sa, list):
                        for u in sa:
                            if isinstance(u, str) and u.startswith("http"):
                                sameas_urls.add(u)
            except Exception as e:
                bad_jsonld.append(f"{p_path}: invalid JSON-LD syntax ({str(e)[:60]})")

        pws = [inp for inp in dom.inputs if inp.get("type", "").lower() == "password"]
        if pws and not re.search(r"/(?:wp-login|admin|account|signin|login)", p_path, re.I):
            pw_inputs.append(f"{p_path} ({len(pws)} password input(s))")
        prechk = [inp for inp in dom.inputs if inp.get("type", "").lower() == "checkbox" and "checked" in inp]
        if prechk:
            prechecked_boxes.append(f"{p_path} ({len(prechk)} pre-checked)")

        # Detect lead / contact forms collecting personal data (email / phone / message)
        has_email_or_tel_input = any(
            inp.get("type", "").lower() in ("email", "tel")
            or any(k in (inp.get("name", "") + " " + inp.get("id", "")).lower() for k in ("email", "phone", "tel", "mail"))
            for inp in dom.inputs
        )
        if dom.forms and (has_email_or_tel_input or dom.textareas):
            pages_with_lead_forms.append(p_path)
        if PRIVACY_SLUG_RX.search(p_path):
            privacy_policy_links.add(page_url)

        for dlg in dom.dialogs:
            if dlg["tag"] == "aside":
                bad_jsonld.append(f"{p_path}: <aside role='dialog'> violates ARIA spec (use <div> or <dialog>)")

        for lnk in dom.links_head:
            href_l = lnk.get("href", "")
            if "fonts.googleapis.com" in href_l and "%2b" in href_l.lower():
                font_pct2b_hits.append(f"{p_path}: {href_l[:90]}")

        if "publisher.js" in raw_html and "publication-id-free" in raw_html:
            pub_free_hits.append(p_path)

        has_trustpilot_link = False
        for a in dom.anchors:
            href = a["attrs"].get("href", "").strip()
            rel_tokens = set(a["attrs"].get("rel", "").lower().split())
            target_attr = a["attrs"].get("target", "")
            atext = a.get("text", "").strip()

            if href in ("", "#"):
                empty_hrefs.append(f"{p_path} ('{atext[:30]}')")
                continue
            if "%22" in href or '"' in href:
                go_bad_quotes.append(f"{p_path} -> {href[:80]}")

            # Check in-page #anchor targets (catches dead footer/nav anchors & relative #section links broken on subpages)
            if href.startswith("#") and len(href) > 1 and not href.startswith(("#!", "#/")):
                frag_id = urllib.parse.unquote(href[1:]).strip()
                if frag_id and frag_id.lower() not in ("top", "0") and frag_id not in dom.element_ids:
                    broken_fragment_links.append(f"{p_path} -> '{atext[:28] or href}' ({href} has no matching id='{frag_id}' on this page)")
                continue

            if "trustpilot.com" in href.lower():
                has_trustpilot_link = True

            if "google.com/preferences/" in href:
                q_val = urllib.parse.parse_qs(urllib.parse.urlparse(href).query).get("q", [""])[0]
                if "/" in q_val.replace("https://", "").replace("http://", "").rstrip("/"):
                    pref_source_subfolder_hits.append(f"{p_path} -> ?q={q_val}")

            is_cloaked = any(pref in href for pref in CLOAKED_REDIRECT_PREFIXES)
            if is_cloaked:
                full_go = urllib.parse.urljoin(page_url, href)
                if urllib.parse.urlparse(full_go).hostname == host:
                    go_links_all.add(full_go)
                    if "sponsored" not in rel_tokens or "nofollow" not in rel_tokens:
                        go_missing_rel.append(f"{p_path} -> {href}")
                    if target_attr != "_blank":
                        go_missing_blank.append(f"{p_path} -> {href}")

            if href.lower().startswith("mailto:"):
                raw_addr = urllib.parse.unquote(href[7:].split("?", 1)[0]).strip()
                if "@" in raw_addr:
                    mailto_emails.setdefault(raw_addr.lower(), p_path)
                continue
            if href.startswith(("tel:", "javascript:")):
                continue

            full_link = urllib.parse.urljoin(page_url, href)
            lp_parsed = urllib.parse.urlparse(full_link)
            if lp_parsed.hostname == host:
                if PRIVACY_SLUG_RX.search(lp_parsed.path):
                    privacy_policy_links.add(f"{origin}{lp_parsed.path}")
                if (lp_parsed.path or "/").rstrip("/") == p_path.rstrip("/") and lp_parsed.fragment:
                    frag_id = urllib.parse.unquote(lp_parsed.fragment).strip()
                    if frag_id and not frag_id.startswith(("!", "/")) and frag_id.lower() not in ("top", "0") and frag_id not in dom.element_ids:
                        broken_fragment_links.append(f"{p_path} -> '{atext[:28] or href}' (#{frag_id} missing on {p_path})")
                if a["in_main"]:
                    norm_target = f"{origin}{lp_parsed.path}"
                    incoming_main_links[norm_target.rstrip("/") or "/"] += 1
                    if atext.lower() in JUNK_ANCHOR_TEXTS:
                        junk_anchors.append(f"{p_path} -> '{atext}' ({lp_parsed.path})")
            elif lp_parsed.scheme in ("http", "https") and lp_parsed.hostname and lp_parsed.hostname != host:
                ext_h = lp_parsed.hostname.lower()
                base_soc = re.sub(r"^(?:www|m|mobile)\.", "", ext_h)
                if base_soc in SOCIAL_ROOT_DOMAINS and lp_parsed.path.strip("/") == "" and not lp_parsed.query:
                    bare_social_links.append(f"{p_path} -> {href} (bare {base_soc} root without profile slug)")
                if "sponsored" not in rel_tokens and not is_cloaked and not any(
                    s in ext_h for s in ("google.com", "facebook.com", "twitter.com", "x.com", "t.me", "instagram.com", "linkedin.com", "youtube.com")
                ):
                    external_ref_urls.setdefault(full_link, p_path)

        alts_joined = []
        for im_i, im in enumerate(dom.images):
            src = im.get("src", "").strip()
            alt_v = im.get("alt", "").strip()
            if alt_v:
                alts_joined.append(alt_v)
            if not src or src.startswith("data:"):
                continue
            # Empty alt="" is valid WCAG markup for decorative graphics; flag only omitted alt attributes
            if "alt" not in im and im.get("role", "").lower() not in ("presentation", "none") and im.get("aria-hidden", "").lower() != "true":
                imgs_missing_alt.append(f"{p_path} -> {src[:70]}")
            if not im.get("width") or not im.get("height"):
                imgs_missing_dims.append(f"{p_path} -> {src[:70]}")
            if im_i == 0 and im.get("loading", "").lower() == "lazy":
                lcp_lazy_pages.append(f"{p_path} ({src[:60]})")
            full_im = urllib.parse.urljoin(page_url, src)
            im_parsed = urllib.parse.urlparse(full_im)
            im_host = (im_parsed.hostname or "").lower()
            if any(im_host == sh or im_host.endswith("." + sh) for sh in STOCK_PLACEHOLDER_HOSTS):
                stock_placeholder_img_hits.append(f"{p_path} -> {full_im[:80]}")
            if AI_FILENAME_RX.search(urllib.parse.unquote(im_parsed.path)):
                ai_filename_hits.append(f"{p_path} -> {urllib.parse.unquote(im_parsed.path)}")
            if im_host == host and re.search(r"\.(?:webp|jpe?g|png|avif)$", im_parsed.path, re.I):
                raster_assets.setdefault(full_im, p_path)

        missing_svg_dim_on_page = False
        for sv in dom.svgs:
            if not sv.get("width") or not sv.get("height"):
                missing_svg_dim_on_page = True
            vb_parts = re.split(r"[\s,]+", sv.get("viewbox", "").strip())
            try:
                vb_w = float(vb_parts[2]) if len(vb_parts) == 4 else float(re.sub(r"[^\d.]", "", sv.get("width", "0")) or 0)
            except ValueError:
                vb_w = 0.0
            if vb_w >= 280 and sv.get("_prims", 0) >= 8 and sv.get("_paths", 0) <= 2:
                code_drawn_svg_hits.append(f"{p_path} (viewBox width={int(vb_w)}, primitives={sv.get('_prims')})")
        if missing_svg_dim_on_page:
            svgs_missing_dims.append(p_path)

        vis_text = " ".join(" ".join(dom.body_text_parts).split())
        main_text = " ".join(" ".join(dom.main_text_parts).split()) or vis_text
        footer_text = " ".join(" ".join(dom.footer_text_parts).split())
        words = vis_text.split()

        if UNICODE_FLAG_RX.search(vis_text):
            unicode_flag_pages.append(p_path)

        # Detect live default CMS starter / demo content (/hello-world/, /sample-page/, /category/uncategorized/)
        # and separate intentional author/category/tag archive pages so neither duplicates thin_pages.
        is_starter_page = False
        is_archive_page = False
        if not is_noindex:
            if STARTER_SLUG_RX.search(p_path) or STARTER_COPY_RX.search(vis_text):
                starter_cms_hits.append(f"{p_path} (default CMS starter/demo page is live & indexable)")
                is_starter_page = True
            elif "/category/uncategorized" in p_path.lower():
                starter_cms_hits.append(f"{p_path} (default WordPress 'Uncategorized' archive is indexable)")
                is_starter_page = True
            elif ARCHIVE_SLUG_RX.search(p_path):
                indexable_archive_pages.append(f"{p_path} ({len(words)} words)")
                is_archive_page = True

        for ph_label, ph_rx in PLACEHOLDER_PATTERNS:
            if ph_rx.search(raw_html if "HTML omitted" in ph_label else vis_text):
                placeholder_hits.append(f"{p_path}: {ph_label}")
        # Detect missing space across inline tags inside H1/H2 (e.g. <h1><span>Expert PR</span>link</h1> -> 'Expert PRlink')
        for h_tag, h_inner in re.findall(r"<(h[12])\b[^>]*>(.*?)</\1>", raw_html, flags=re.I | re.S):
            m_glued = re.search(r"([A-Za-z\u0400-\u04FF]{2,})</(?:span|strong|em|b|i|mark)>([A-Za-z\u0400-\u04FF]{2,})", h_inner)
            if m_glued and (m_glued.group(1)[-1].isupper() or m_glued.group(2)[0].isupper()):
                heading_glued_space_hits.append(f"{p_path}: missing space across inline tag in <{h_tag.lower()}> ('{m_glued.group(1)}{m_glued.group(2)}')")
                break
        for old_n in old_names:
            if re.search(rf"\b{re.escape(old_n)}\b", vis_text, re.I):
                placeholder_hits.append(f"{p_path}: leftover brand/template name '{old_n}'")

        for pre_txt in dom.pre_code_blocks:
            if re.search(r"<(?:div|section|table|a|span|h[1-6])\s", pre_txt, re.I):
                pre_code_html_leaks.append(p_path)
                break

        strong_p_cnt = sum(1 for c in dom.paragraphs_strong_counts if c >= 3)
        if strong_p_cnt > 0:
            strong_spam_pages.append(f"{p_path} ({strong_p_cnt} para)")

        if len(words) < 300 and not legal_slug_rx.search(p_path) and not is_starter_page and not is_archive_page:
            thin_pages.append(f"{p_path} ({len(words)} words)")

        if re.search(r"\b(?:PWA|web\s*app\s*manifest|install\s+app|add\s+to\s+home\s+screen)\b", vis_text, re.I):
            if not (has_manifest and has_apple_icon and has_theme_color):
                pwa_promised_without_manifest.append(f"{p_path} (manifest={has_manifest}, apple-icon={has_apple_icon}, theme-color={has_theme_color})")

        # Mask secrets strictly — record only the pattern label and page path, NEVER the secret string!
        for sec_lbl, sec_rx in SECRET_PATTERNS:
            if sec_rx.search(raw_html):
                secret_leaks.append(f"{p_path}: {sec_lbl} [REDACTED]")

        # --- Section 7 Anti-AI Checks ---
        # Item 48: Em-dash (—, U+2014) & Arrow chains (→, U+2192)
        combined_surface = " ".join([title, desc, vis_text, " ".join(alts_joined), " ".join(dom.ld_json_blocks)])
        emdash_cnt = combined_surface.count("\u2014") + raw_html.lower().count("&mdash;")
        arrow_cnt = combined_surface.count("\u2192") + raw_html.lower().count("&rarr;")
        if emdash_cnt > 0 or arrow_cnt > 0:
            emdash_arrow_hits.append(f"{p_path} (em-dash '—': {emdash_cnt}, arrows '→': {arrow_cnt})")

        # Item 49: AI List Formatting (<li><strong>Term:</strong>), Raw Markdown, Title Case
        html_no_scripts = SCRIPT_STYLE_STRIP_RX.sub(" ", raw_html)
        total_li = len(LI_TAG_RX.findall(html_no_scripts))
        bold_colon_li = len(BOLD_COLON_LI_RX.findall(html_no_scripts))
        bold_li_ratio = round((bold_colon_li / total_li) * 100) if total_li else 0
        if (bold_colon_li >= 5 and bold_li_ratio >= 55) or bold_colon_li >= 8:
            ai_list_format_hits.append(f"{p_path} ({bold_colon_li}/{total_li} items = {bold_li_ratio}% '<li><strong>Term:</strong>')")

        for md_lbl, md_rx in RAW_MARKDOWN_PATTERNS:
            m_md = md_rx.search(vis_text)
            if m_md:
                raw_md_hits.append(f"{p_path}: {md_lbl} ('{m_md.group(0)[:35].strip()}')")

        if not page_lang.startswith("en") and page_lang != "default":
            tc_headings = [htxt for lvl, htxt in dom.headings if lvl in (1, 2, 3) and is_title_case_heading(htxt)]
            if len(tc_headings) >= 2:
                title_case_hits.append(f"{p_path} ({len(tc_headings)} headings, e.g. '{tc_headings[0][:45]}')")

        # Item 50: Hidden LLM Unicode Watermarks
        zw_cnt = len(ZW_WATERMARK_RX.findall(raw_html))
        mid_bom_cnt = raw_html[1:].count("\ufeff")
        stray_zwj = len(re.findall(r"[\w\s]\u200d[\w\s]", raw_html, flags=re.UNICODE))
        tot_zw = zw_cnt + mid_bom_cnt + stray_zwj
        if tot_zw > 0:
            zw_unicode_hits.append(f"{p_path} ({tot_zw} chars: ZWSP/ZWNJ/SHY={zw_cnt}, BOM={mid_bom_cnt}, ZWJ={stray_zwj})")

        # Item 51: Sentence Burstiness (CV) & AI Cliché Dictionary
        cv_val, sent_cnt = (None, 0)
        if not legal_slug_rx.search(p_path):
            cv_val, sent_cnt = compute_sentence_burstiness(main_text)
            if cv_val is not None and cv_val < 0.32:
                low_burstiness_hits.append(f"{p_path} (CV={cv_val} across {sent_cnt} sentences — flat robotic rhythm)")
            for cl_lbl, cl_rx in AI_CLICHE_PATTERNS:
                if cl_rx.search(vis_text):
                    ai_cliche_hits.append(f"{p_path}: '{cl_lbl}'")

        # Item 52: Zipf's Law & Keyword Over-Stuffing
        top_word_str = "-"
        if len(words) >= 320 and not legal_slug_rx.search(p_path):
            all_alpha = re.findall(r"[^\W\d_]{2,}", vis_text.lower(), flags=re.UNICODE)
            if len(all_alpha) >= 250:
                freqs = collections.Counter(all_alpha)
                func_max = max((cnt for w, cnt in freqs.items() if w in FUNCTION_WORDS), default=0)
                content_counts = [(w, cnt) for w, cnt in freqs.items() if len(w) >= 4 and w not in STOPWORDS and w not in FUNCTION_WORDS]
                content_counts.sort(key=lambda x: -x[1])
                if content_counts:
                    tw, tcnt = content_counts[0]
                    tpct = round((tcnt / len(all_alpha)) * 100, 2)
                    top_word_str = f"{tw} ({tpct}%)"
                    if tpct > 3.3 or (func_max > 0 and tcnt > func_max and len(all_alpha) >= 400):
                        zipf_stuffing_hits.append(f"{p_path}: '{tw}' = {tpct}% ({tcnt}x vs top function word {func_max}x)")

        # Item 53: Vibecoding Comments & Fake Placeholder Contacts
        for vb_lbl, vb_rx in VIBECODE_PATTERNS:
            if vb_rx.search(raw_html):
                vibecode_hits.append(f"{p_path}: {vb_lbl}")

        # Item 54 & 55: Visual AI-Slop & Fake FOMO
        if GRADIENT_TEXT_CSS_RX.search(raw_html):
            visual_aislop_hits.append(f"{p_path}: CSS gradient text (background-clip: text)")
        ui_surfaces = " ".join([ht for lvl, ht in dom.headings if lvl <= 3] + dom.buttons_text + [a.get("text", "") for a in dom.anchors])
        em_found = sorted(set(EMOJI_UI_RX.findall(ui_surfaces)))
        if len(em_found) >= 2:
            visual_aislop_hits.append(f"{p_path}: decorative UI emojis instead of SVG icons ({''.join(em_found)})")
        m_fomo = FOMO_COUNTER_RX.search(vis_text)
        if m_fomo:
            fomo_fake_hits.append(f"{p_path}: FOMO counter '{m_fomo.group(0)}'")

        # Item 57: Unlinked Trustpilot & Outdated Year Mismatch
        if re.search(r"trustpilot[^.]{0,35}\b[45][.,]\d\b|\b[45][.,]\d\s*★?\s*trustpilot", vis_text, re.I) and not has_trustpilot_link:
            fake_trustpilot_hits.append(p_path)
        cur_yr = dt.datetime.now().year
        title_years = sorted(int(y) for y in set(re.findall(r"\b(202[2-9])\b", title)))
        footer_years = sorted(int(y) for y in set(re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–—]\s*)?(202[0-9])", footer_text or vis_text, re.I)))
        if footer_years and max(footer_years) < cur_yr:
            year_mismatch_hits.append(f"{p_path} (outdated Footer ©={max(footer_years)} vs current year {cur_yr})")
        elif title_years and footer_years and max(title_years) < max(footer_years):
            year_mismatch_hits.append(f"{p_path} (stale Title year={max(title_years)} vs Footer ©={max(footer_years)})")

        ac.anti_ai_pages.append({
            "path": p_path,
            "emdash": emdash_cnt,
            "arrows": arrow_cnt,
            "bold_colon_li": f"{bold_colon_li}/{total_li}" if total_li else "0/0",
            "strong_p": strong_p_cnt,
            "cv": cv_val if cv_val is not None else "-",
            "top_word": top_word_str,
            "zw": tot_zw,
        })

        ac.crawled_pages[p_path] = {
            "url": page_url,
            "lang": page_lang,
            "title": title,
            "h1": dom.h1s[0] if dom.h1s else "",
            "words": len(words),
            "title_tok": tokenize_keywords(title),
            "h1_tok": tokenize_keywords(dom.h1s[0] if dom.h1s else ""),
        }

    # --- Record Crawl Findings Across Sections ---
    if non_200_in_sm:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "Non-200 / redirecting / broken URLs inside XML Sitemap",
               f"{len(non_200_in_sm)} URL(s): {'; '.join(non_200_in_sm[:8])}",
               "Including 301 redirects or 404 URLs inside `sitemap.xml` wastes crawl budget and triggers 'Sitemap contains URLs which are blocked or redirecting' warnings in Search Console.",
               "Filter your sitemap generator so only direct, canonical `200 OK` pages are emitted.",
               "100% of URLs listed in `sitemap.xml` return HTTP `200 OK`.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "OK",
               "HTTP 200 OK status on all crawled sitemap URLs",
               f"Verified {len(ac.crawled_pages)} page(s) — all return direct HTTP 200 OK.")

    if noindex_leaks:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "Production noindex leak (<meta name='robots'> or X-Robots-Tag)",
               f"Found noindex on {len(noindex_leaks)} sitemap page(s): {'; '.join(noindex_leaks[:8])}",
               "Leftover staging `noindex` directives silently drop production pages from Google and AI search engines.",
               "Remove `noindex` from HTML `<meta name=\"robots\">` (e.g., WordPress 'Discourage search engines' checkbox or page SEO settings) and remove global `X-Robots-Tag: noindex` headers in Nginx/Apache.",
               "Zero indexable sitemap pages carry `noindex` in HTML meta tags or HTTP headers.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "OK",
               "Zero accidental noindex directives on crawled pages",
               "HTML meta robots and HTTP X-Robots-Tag headers allow indexing across all checked pages.")

    if disallow_noindex_conflicts:
        ac.add(sec9, "P1", "FAIL",
               "Simultaneous robots.txt Disallow + HTML meta noindex conflict",
               f"Conflicting pages: {', '.join(disallow_noindex_conflicts[:8])}",
               "When a URL is blocked by `Disallow` in `robots.txt`, Googlebot cannot fetch the page to see its `<meta name=\"robots\" content=\"noindex\">` tag — leaving stale URLs stuck in search results.",
               "Remove the `Disallow` rule in `/robots.txt` for pages intended to be deindexed via `meta noindex` until Google drops them from the index.",
               "Crawlers can read `noindex` tags without being blocked by `robots.txt`.")

    if dup_heads or bad_canonicals:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "Self-referencing canonical URL & single <head> block integrity",
               f"Canonical issues: {bad_canonicals[:6]} | Duplicate <head>: {dup_heads[:6]}",
               "Mismatched trailing slashes, staging domains in `rel=\"canonical\"`, or duplicate `<head>` tags cause Google to ignore your declared canonical and split ranking signals.",
               "Emit a single `<head>` element per document and ensure `<link rel=\"canonical\">` is self-referencing with exact scheme, host, and trailing-slash parity matching `sitemap.xml`.",
               "Every indexable page has exactly one `<head>` and an exact self-referencing canonical URL.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "OK",
               "Self-referencing canonical URL & single <head> block integrity",
               "All crawled pages have a single `<head>` and valid self-referencing canonical tags.")

    if bad_titles or bad_descs or bad_h1s:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "FAIL",
               "Title (<=65 chars), Meta Description (50–160 chars) & single H1 per page",
               f"Title issues ({len(bad_titles)}): {bad_titles[:4]} | Description issues ({len(bad_descs)}): {bad_descs[:4]} | H1 issues ({len(bad_h1s)}): {bad_h1s[:4]}",
               "Missing or truncated titles/descriptions reduce SERP CTR and force search engines to rewrite snippets; missing or multiple H1 tags weaken topical hierarchy.",
               "Write unique `<title>` tags (<=60–65 chars), unique `<meta name=\"description\">` summaries (120–155 chars), and keep exactly one `<h1>` per page.",
               "Zero pages with missing/overlong Title or Description tags, and exactly 1 `<h1>` per page.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "OK",
               "Title length, Meta Description length & single H1 hierarchy",
               "Title, Meta Description, and H1 tags are within optimal bounds across all crawled pages.")

    if bad_jsonld:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "FAIL",
               "Schema.org JSON-LD syntax validity & zero double-escaping",
               f"JSON-LD / ARIA issues: {bad_jsonld[:5]}",
               "Malformed JSON-LD or double-serialized strings (`\"\\\"...\\\"\"`, `\\u0026`) invalidate structured data in Google Rich Results and AI entity graphs.",
               "Serialize the entire JSON-LD `@graph` once as a structured dictionary/object (in WordPress SEO plugins, Shopify/Next.js `JSON.stringify`, or Joomla schema plugins without pre-escaping individual fields).",
               "All `application/ld+json` blocks parse cleanly with zero syntax errors or double-escaped quotes.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P0", "OK",
               "Schema.org JSON-LD syntax validity & zero double-escaping",
               "All `application/ld+json` blocks parse cleanly without double-escaped characters.")

    if breadcrumb_on_home:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "WARN",
               "Redundant BreadcrumbList JSON-LD on root homepage '/'",
               f"BreadcrumbList schema detected on root path: {breadcrumb_on_home}",
               "A single-item `BreadcrumbList` on the root homepage adds noisy, non-hierarchical markup.",
               "Render `BreadcrumbList` structured data only on internal pages (`depth >= 1`), omitting it on `/`.",
               "Root homepage `/` omits single-item `BreadcrumbList` markup.")

    if sameas_urls:
        broken_sameas = []
        for su in sorted(sameas_urls)[:15]:
            sr = http_fetch(su, timeout=8.0)
            if sr["status"] in (404, 410):
                broken_sameas.append(f"{su} (HTTP {sr['status']})")
        if broken_sameas:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "FAIL",
                   "Live HTTP 200 verification of Organization.sameAs profile URLs",
                   f"Broken/deleted sameAs profiles: {', '.join(broken_sameas)}",
                   "Pointing `Organization.sameAs` to dead or suspended social profiles undermines entity trust in Google Knowledge Graph and LLMs.",
                   "Remove dead or unverified URLs from `Organization.sameAs` so only live, public `HTTP 200` profiles remain.",
                   "Every URL in `Organization.sameAs` resolves publicly.")

    if hreflang_map:
        hl_errors = []
        for src_u, pairs in hreflang_map.items():
            if "x-default" not in pairs:
                hl_errors.append(f"{src_u}: missing x-default")
            for _, dst_u in pairs.items():
                if dst_u in hreflang_map and src_u not in hreflang_map[dst_u].values():
                    hl_errors.append(f"non-reciprocal hreflang between {src_u} and {dst_u}")
        if hl_errors:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "FAIL",
                   "Reciprocal hreflang tags & x-default presence",
                   "; ".join(hl_errors[:6]),
                   "Google ignores non-reciprocal `hreflang` annotations, causing wrong-language pages to rank in regional SERPs.",
                   "Ensure every localized page links reciprocally to all language siblings (including self) and declares an `x-default` fallback URL.",
                   "100% reciprocal `hreflang` matrix with `x-default` across all language variants.")
        else:
            ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "OK",
                   "Reciprocal hreflang tags & x-default presence",
                   f"Verified {len(hreflang_map)} multilingual page(s) — all return links and x-default match.")

    if missing_og:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "FAIL",
               "Complete OpenGraph metadata (og:title, og:description, og:image)",
               f"Incomplete OpenGraph tags on {len(missing_og)} page(s): {', '.join(missing_og[:6])}",
               "Missing OpenGraph tags produce broken or image-less link previews across Slack, Telegram, X, LinkedIn, Facebook, and iMessage.",
               "Output `og:title`, `og:description`, `og:url`, `og:site_name`, `og:image` (1200x630px), and `twitter:card` (`summary_large_image`) on all public pages.",
               "All content pages expose complete OpenGraph and Twitter Card tags.")

    # --- On-Page Title & H1 Uniqueness Check across crawled pages (Section 8 #64) ---
    content_entries = [(p, d) for p, d in ac.crawled_pages.items() if not legal_slug_rx.search(p)]
    for i in range(len(content_entries)):
        for j in range(i + 1, len(content_entries)):
            p1, a = content_entries[i]
            p2, b = content_entries[j]
            if a["lang"] != b["lang"]:
                continue
            t_exact = bool(a["title"]) and a["title"].lower() == b["title"].lower()
            h_exact = bool(a["h1"]) and a["h1"].lower() == b["h1"].lower()
            t_sim = jaccard_sim(a["title_tok"], b["title_tok"])
            h_sim = jaccard_sim(a["h1_tok"], b["h1_tok"])
            if t_exact or h_exact or t_sim >= 0.60 or h_sim >= 0.60:
                ac.title_overlap_pairs.append({
                    "page_a": p1,
                    "page_b": p2,
                    "title_a": a["title"],
                    "title_b": b["title"],
                    "h1_a": a["h1"],
                    "h1_b": b["h1"],
                    "title_sim_pct": 100 if t_exact else round(t_sim * 100),
                    "h1_sim_pct": 100 if h_exact else round(h_sim * 100),
                    "exact_dup": t_exact or h_exact,
                })

    if ac.title_overlap_pairs:
        preview = "; ".join(
            f"{c['page_a']} <-> {c['page_b']} (Title {c['title_sim_pct']}%, H1 {c['h1_sim_pct']}%)"
            for c in ac.title_overlap_pairs[:6]
        )
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "WARN",
               "Duplicate or heavily overlapping On-Page Title & H1 tags across same-language URLs",
               f"Detected {len(ac.title_overlap_pairs)} page pair(s) with >=60% Title/H1 overlap: {preview}",
               "Duplicate or near-identical `<title>` and `<h1>` tags across multiple pages make it harder for search engines and users to distinguish each URL's primary topic.",
               "Give every indexable page a distinct `<title>` and `<h1>` reflecting its unique sub-topic, or consolidate redundant duplicate pages via a 301 redirect.",
               "Pairwise keyword overlap in `Title` and `H1` between same-language pages stays `< 60%` with zero exact duplicates.")
    else:
        ac.add("8. Indexing Readiness, Meta & Schema.org", "P1", "OK",
               "Unique On-Page Title & H1 focus across crawled content pages",
               f"Compared {len(content_entries)} content page(s) — zero duplicate or >=60% overlapping Title/H1 pairs detected.")

    # Orphan pages in <main>
    orphans = [
        p for p in ac.crawled_pages
        if p != "/" and not legal_slug_rx.search(p) and incoming_main_links.get(f"{origin}{p}".rstrip("/"), 0) == 0
    ]
    if orphans:
        ac.add("1. Links, CTAs & Redirects", "P1", "WARN",
               "Orphan content pages lacking contextual in-body (<main>) internal links",
               f"{len(orphans)} page(s) receive zero links from `<main>` content blocks: {', '.join(orphans[:8])}",
               "Pages linked only from XML sitemaps or crowded footers receive minimal internal PageRank and weaker topical context.",
               "Add descriptive contextual internal links from relevant parent hubs or articles inside `<main>`.",
               "Every core content page receives at least 1–2 contextual internal links from `<main>`.")

    if empty_hrefs or go_bad_quotes or junk_anchors or broken_fragment_links or bare_social_links:
        ac.add("1. Links, CTAs & Redirects", "P0" if (empty_hrefs or go_bad_quotes) else "P1", "FAIL",
               "Dead placeholder links (href='#'), broken #anchor targets, bare social-root placeholders, %22 quotes, or generic anchors",
               f"href='#': {empty_hrefs[:4] or '0'} | Broken #anchors ({len(broken_fragment_links)}): {broken_fragment_links[:5] or '0'} | Bare social roots ({len(bare_social_links)}): {bare_social_links[:4] or '0'} | %22 leaks: {go_bad_quotes[:4] or '0'} | Generic anchors: {junk_anchors[:4] or '0'}",
               "Dead `href=\"#\"` placeholders, `#section` links whose target `id` does not exist on that page (common when relative `#about` links sit in a shared header/footer on subpages), and social icons pointing to bare `facebook.com`/`twitter.com` homepages break navigation and erode brand trust.",
               "Point in-page anchors to existing element IDs (use root-relative `/#section` in shared headers/footers so they work from every subpage), link social icons to real brand profiles (or remove unused icons), and replace `href=\"#\"` placeholders.",
               "Zero dead `href=\"#\"` links, 100% of `#anchor` fragments match a real DOM `id` (or use `/#section`), and every social icon points to a real brand profile.")
    else:
        ac.add("1. Links, CTAs & Redirects", "P0", "OK",
               "Link hygiene (zero href='#', broken #anchors, bare social placeholders, %22 leaks, or generic anchors)",
               "All in-page `#anchor` targets, external social profile URLs, and internal anchors are clean.")

    if go_links_all:
        bad_go_targets = []
        for gu in sorted(go_links_all)[:25]:
            gr = http_fetch(gu, follow_redirects=False, timeout=8.0)
            gloc = gr["headers"].get("location", "")
            gxrob = gr["headers"].get("x-robots-tag", "")
            if gr["status"] not in (301, 302, 303, 307, 308) or not gloc or gloc in ("/", f"{origin}/"):
                bad_go_targets.append(f"{urllib.parse.urlparse(gu).path} -> HTTP {gr['status']} Location='{gloc}'")
            elif "noindex" not in gxrob.lower():
                bad_go_targets.append(f"{urllib.parse.urlparse(gu).path} -> missing X-Robots-Tag: noindex")
        for pref in CLOAKED_REDIRECT_PREFIXES:
            idx_r = http_fetch(f"{origin}{pref}", follow_redirects=False, timeout=6.0)
            if idx_r["status"] == 200 and any(gu.startswith(f"{origin}{pref}") for gu in go_links_all):
                bad_go_targets.append(f"{pref} exposes a public 200 OK directory/index page!")

        if bad_go_targets or go_missing_rel or go_missing_blank:
            ac.add("1. Links, CTAs & Redirects", "P0" if bad_go_targets else "P1", "FAIL",
                   "Outbound cloaked / affiliate redirects (/go/, /out/): 302, noindex, rel='nofollow sponsored', target='_blank'",
                   f"Redirect issues: {bad_go_targets[:5]} | Missing rel='nofollow sponsored' ({len(go_missing_rel)}) | Missing target='_blank' ({len(go_missing_blank)})",
                   "Commercial outbound routes without `rel=\"nofollow sponsored\"` and `X-Robots-Tag: noindex` violate Google's link spam guidelines and risk getting cloaked redirect slugs indexed.",
               "Serve outbound tracking routes via server-side `302/307` with `X-Robots-Tag: noindex, nofollow`, disable directory listing on `/go/`, and add `rel=\"nofollow sponsored noopener\" target=\"_blank\"` on commercial links.",
                   "All outbound tracking routes return `302/307` with `X-Robots-Tag: noindex` and carry `nofollow sponsored` + `_blank`.")
        else:
            ac.add("1. Links, CTAs & Redirects", "P0", "OK",
                   "Outbound cloaked / affiliate redirects (302 + noindex + sponsored + _blank)",
                   f"Verified {min(len(go_links_all), 25)} outbound redirect route(s) — all properly configured.")

    # Check Privacy Policy presence when forms collect personal data (email/phone/message)
    missing_privacy_for_forms = ""
    if pages_with_lead_forms:
        live_privacy_ok = False
        candidates_priv = list(privacy_policy_links)[:4] or [f"{origin}/privacy-policy/", f"{origin}/privacy/"]
        for pu in candidates_priv:
            pr_chk = http_fetch(pu, timeout=8.0, max_bytes=32_768)
            if pr_chk["status"] == 200:
                live_privacy_ok = True
                break
        if not privacy_policy_links or not live_privacy_ok:
            missing_privacy_for_forms = (
                f"Forms collect personal data on {pages_with_lead_forms[:4]}, "
                f"but {'zero Privacy Policy links were found on crawled pages' if not privacy_policy_links else 'linked Privacy Policy returned non-200'}"
                + (" (probed /privacy-policy/ -> non-200)" if not live_privacy_ok else "")
            )

    if pw_inputs or prechecked_boxes or missing_privacy_for_forms:
        ac.add("2. Forms, Modals & Data Security", "P0" if pw_inputs else "P1", "FAIL",
               "Form safety & compliance: unexpected password fields, pre-checked consent boxes, or missing Privacy Policy",
               f"input[type=password]: {pw_inputs or '0'} | Pre-checked checkboxes: {prechecked_boxes or '0'} | Privacy Policy: {missing_privacy_for_forms or 'OK'}",
               "Password inputs on public pages risk Google Safe Browsing phishing flags, pre-checked boxes violate GDPR/ePrivacy, and collecting user names/emails without a live Privacy Policy violates data-protection rules and ad-network requirements.",
               "Remove `input[type=password]` from non-auth pages, leave consent checkboxes unchecked by default, and publish a live `200 OK` Privacy Policy linked in the footer and next to lead forms.",
               "Zero unexpected password fields, zero pre-checked consent boxes, and a live Privacy Policy linked alongside forms.")
    else:
        ac.add("2. Forms, Modals & Data Security", "P0", "OK",
               "Form safety & Privacy Policy compliance (zero unexpected password fields or pre-checked boxes)",
               "Public forms contain 0 unexpected password fields, 0 pre-checked checkboxes, and link to a live Privacy Policy." if pages_with_lead_forms else "Public pages contain 0 unexpected password fields and 0 pre-checked checkboxes.")

    if pages_with_lead_forms:
        ac.add(sec11, "P0", "MANUAL",
               "Live form delivery not confirmed yet",
               f"Forms found on {len(pages_with_lead_forms)} page(s): {pages_with_lead_forms[:6]}",
               "A form can show a success message while its emails never arrive, so leads are lost silently.",
               "Run Phase 2.5: submit one coded test per unique form and confirm where each one arrived.",
               "The owner confirms receipt of every coded test.")

    sec12 = "12. Browser Console, Accessibility & Code Security"
    if secret_leaks:
        ac.add(sec12, "P0", "FAIL",
               "Exposed private API keys or secret tokens in public HTML/JS",
               "; ".join(secret_leaks[:5]),
               "Private API keys embedded in client-side HTML/JS can be scraped in seconds, leading to unauthorized billing and data theft.",
               "Revoke and rotate the exposed credentials immediately, move API calls to a server-side endpoint, and load secrets strictly from gitignored environment variables.",
               "Zero private API keys or secret tokens appear in public HTML/JS bundles.")
    else:
        ac.add(sec12, "P0", "OK",
               "Zero private API keys or secret tokens in crawled HTML",
               "No exposed secret tokens detected in public HTML.")

    if font_pct2b_hits:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P0", "FAIL",
               "Malformed %2b encoding in Google Fonts URL (causes HTTP 400)",
               "; ".join(font_pct2b_hits[:4]),
               "URL-encoding `+` into `%2b` inside Google Fonts stylesheet links causes Google's CDN to return HTTP 400, breaking custom typography across the site.",
               "Render Google Fonts `<link>` URLs with literal `+` characters (unescaped in your CMS/template) or self-host `.woff2` font files.",
               "All webfont stylesheet requests return `200 OK` and `document.fonts.size > 0`.")

    if pub_free_hits or pref_source_subfolder_hits:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P1", "FAIL",
               "Google Preferred Sources ('Add as preferred source') link configuration",
               f"Unconfigured publication-id-free script: {pub_free_hits} | Subfolder in ?q= parameter: {pref_source_subfolder_hits}",
               "Passing a subfolder (`/de/`, `/blog/`) in `?q=` or leaving `publication-id-free` breaks Google's Preferred Sources lookup.",
               "Pass only the clean root domain or subdomain in `https://www.google.com/preferences/source?q=<domain>` and remove placeholder `publisher.js` snippets.",
               "Google Preferred Sources link passes a clean domain parameter.")

    if starter_cms_hits:
        ac.add("6. Copy, Localization & Content Integrity", "P0", "FAIL",
               "Default CMS starter / demo content live and indexable (/hello-world/, /sample-page/, /category/uncategorized/)",
               "; ".join(starter_cms_hits[:6]),
               "Shipping default CMS demo posts ('Welcome to WordPress. This is your first post', '/sample-page/') or empty 'Uncategorized' archives into Google's index severely damages site quality and brand credibility.",
               "Delete default demo posts/pages (`/hello-world/`, `/sample-page/`) in your CMS and set empty taxonomy/author archives (`/category/uncategorized/`) to `noindex` (or remove them from `sitemap.xml`).",
               "Zero default CMS demo posts/pages or empty 'Uncategorized' archives remain live or listed in `sitemap.xml`.")

    if placeholder_hits or pre_code_html_leaks:
        ac.add("6. Copy, Localization & Content Integrity", "P0", "FAIL",
               "Copy hygiene: leftover placeholders, broken UTF-8 encoding, or accidental <pre><code> HTML blocks",
               f"Placeholders/encoding: {placeholder_hits[:5] or '0'} | Raw HTML rendered as <pre><code>: {pre_code_html_leaks or '0'}",
               "Unreplaced template tokens, mojibake encoding errors, or 4-space-indented HTML rendered as raw code blocks destroy user trust and look broken in search snippets.",
               "Clean up leftover template tokens/mojibake and remove 4-space leading indentation inside Markdown shortcodes/blocks.",
               "Zero placeholder leaks, clean UTF-8 text, and proper HTML rendering.")
    else:
        ac.add("6. Copy, Localization & Content Integrity", "P0", "OK",
               "Copy hygiene, UTF-8 encoding & Markdown/HTML rendering integrity",
               "Zero leftover placeholders, mojibake sequences, or broken `<pre><code>` HTML blocks detected.")

    if heading_glued_space_hits:
        ac.add("6. Copy, Localization & Content Integrity", "P1", "FAIL",
               "Missing space across inline tags inside headings (<h1>/<h2>)",
               "; ".join(heading_glued_space_hits[:6]),
               "Adjacent inline tags without separating whitespace (e.g. `<h1><span>Brand</span>agency</h1>`) merge words visually and in search engine heading extraction.",
               "Insert a literal space (or `&nbsp;` where appropriate) before or after the styled `<span>`/`<strong>` tag inside the heading.",
               "All `<h1>`/`<h2>` headings read cleanly with proper word spacing.")

    if thin_pages:
        ac.add("6. Copy, Localization & Content Integrity", "P1", "WARN",
               "Thin content pages (<300 words)",
               f"{len(thin_pages)} page(s) below 300 words: {', '.join(thin_pages[:6])}",
               "Non-utility pages with very little body copy often struggle to rank or trigger thin-content quality filters.",
               "Expand thin pages with substantive, helpful information or consolidate redundant stubs into a comprehensive parent page.",
               "Core indexable content pages carry substantive depth (>=300 words) or are intentionally concise utility routes.")

    if indexable_archive_pages:
        ac.add("6. Copy, Localization & Content Integrity", "P1", "WARN",
               "Indexable author / category / taxonomy archive pages",
               f"{len(indexable_archive_pages)} indexable archive page(s): {', '.join(indexable_archive_pages[:6])}",
               "Keeping author and category archives indexable is often an intentional editorial choice on multi-author blogs, but empty or single-post archives can create thin archive sprawl.",
               "Confirm whether these author/category archives are intentionally public landing pages; if not needed in Google Search, set thin/unused taxonomy or author archives to `noindex`.",
               "Only intentional, populated archive hubs remain indexable in `sitemap.xml`.")

    if svgs_missing_dims or unicode_flag_pages:
        ac.add("3. Layout, Mobile UX & Safari/WebKit", "P1", "WARN",
               "Explicit width/height on inline <svg> & SVG country flags instead of Unicode flag emojis",
               f"Inline <svg> without width/height: {svgs_missing_dims[:5]} | Unicode flag emojis (broken on Windows): {unicode_flag_pages[:5]}",
               "Inline `<svg>` tags without explicit `width`/`height` attributes can explode to full-viewport width before CSS loads (FOUC/CLS), and Windows renders Unicode flag emojis as two-letter country codes (`US`, `DE`).",
               "Add explicit `width` and `height` attributes to every inline `<svg>` and replace Unicode flag emojis in language/country switchers with crisp inline SVG icons.",
               "Every `<svg>` declares `width` and `height`, and country flags render identically on Windows, macOS, iOS, and Android.")

    # On-page mailto: domain MX check (Section 12 — zero credentials required)
    if mailto_emails:
        bad_mailtos = []
        checked_mail_domains: dict[str, bool] = {}
        for addr, found_p in list(mailto_emails.items())[:15]:
            mdom = addr.split("@", 1)[-1].strip().rstrip(".")
            if not mdom or "." not in mdom:
                bad_mailtos.append(f"{addr} (invalid domain on {found_p})")
                continue
            if mdom not in checked_mail_domains:
                m_mx = doh_resolve(mdom, "MX")
                checked_mail_domains[mdom] = bool(m_mx.get("Answer"))
            if not checked_mail_domains[mdom]:
                bad_mailtos.append(f"{addr} -> domain '{mdom}' has NO MX records (on {found_p})")
        if bad_mailtos:
            ac.add(sec11, "P0", "FAIL",
                   "On-page mailto: contact email domain MX validity",
                   "; ".join(bad_mailtos[:5]),
                   "Publishing a contact email on a domain without MX records (or with a domain typo) causes all customer emails to bounce immediately.",
                   "Fix the email domain typo on your contact links or configure valid `MX` records for that domain.",
                   "Every `mailto:` address displayed on the site belongs to a domain with live `MX` records.")
        else:
            ac.add(sec11, "P1", "OK",
                   "On-page mailto: contact email domain MX validity",
                   f"Verified {len(mailto_emails)} published `mailto:` address(es) — all domains have active MX records.")

    # Favicon & PWA
    fav_hops = trace_redirects(f"{origin}/favicon.ico")
    fav_r = http_fetch(f"{origin}/favicon.ico")
    fav_ct = fav_r["headers"].get("content-type", "").lower()
    fav_is_svg_redirect = any(h["status"] in (301, 302, 307, 308) for h in fav_hops) and ("svg" in fav_ct or fav_r["final_url"].lower().endswith(".svg"))
    ico_sizes = parse_ico_sizes(fav_r["body"]) if fav_r["status"] == 200 else []
    has_48x = any(w % 48 == 0 and w == h for w, h in ico_sizes) if ico_sizes else (not fav_is_svg_redirect and "svg" not in fav_ct)
    if fav_r["status"] != 200 or not has_48x or fav_is_svg_redirect or pwa_promised_without_manifest:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P1", "WARN" if (fav_r["status"] == 200 and not pwa_promised_without_manifest) else "FAIL",
               "Favicon (/favicon.ico 48x48 multiple for Google Search) & Web App Manifest consistency",
               f"/favicon.ico HTTP {fav_r['status']} (final='{fav_r['final_url']}', Content-Type='{fav_ct or '-'}', ICO sizes: {ico_sizes or 'non-ICO'}) | Pages claiming PWA without manifest: {pwa_promised_without_manifest[:4] or '0'}",
               "Google Search requires a stable `/favicon.ico` (or `<link rel=\"icon\">` PNG/ICO) sized as a multiple of `48x48px` (`48x48`, `96x96`, `144x144`); redirecting `/favicon.ico` via 302 to an SVG often fails Google SERP favicon rendering.",
               "Publish a real `48x48px` (or `96x96` / `144x144`) PNG/ICO site icon (`apple-touch-icon` `180x180`), and — if the copy mentions an installable web app/PWA — a valid `manifest.webmanifest` + `theme-color`.",
               "`/favicon.ico` (or primary `<link rel='icon'>`) serves a `48x48` multiple icon and manifest tags match site claims.")
    else:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P1", "OK",
               "Favicon (/favicon.ico) & PWA manifest consistency",
               f"/favicon.ico returns 200 OK {f'(ICO sizes: {ico_sizes})' if ico_sizes else ''}.")

    # --- Section 4 & Item 56: Read-Only EXIF, XMP, C2PA, Neural & Raw AI Dimensions Audit ---
    print(f"[4/5] Running Read-Only binary inspection of images for EXIF, C2PA/AI signatures & raw generator dimensions ({min(len(raster_assets), args.max_images)} files) ...")
    broken_images = []
    ai_neural_images = []
    raw_ai_dim_images = []
    gps_leak_images = []
    broken_ascii_exif = []
    oversize_images = []

    for img_url, found_on in list(raster_assets.items())[: args.max_images]:
        ir = http_fetch(img_url, timeout=10.0, max_bytes=6_000_000)
        im_path = urllib.parse.urlparse(img_url).path
        if ir["status"] != 200 or not ir["body"]:
            broken_images.append(f"{im_path} (HTTP {ir['status']} on {found_on})")
            continue
        info = inspect_image_bytes(ir["body"])
        info["path"] = im_path
        info["found_on"] = found_on
        ac.exif_records.append(info)
        if info.get("is_mp4_disguised") or info.get("is_html_soft200"):
            broken_images.append(f"{im_path} ({'MP4 video saved with image extension!' if info.get('is_mp4_disguised') else 'HTML returned instead of image!'})")
        if info["status"] == "AI_NEURAL":
            ai_neural_images.append(f"{im_path} -> {', '.join(info['ai_markers'])} (Software: {info['software']})")
        if info.get("is_raw_ai_dims") and not re.search(r"favicon|apple-touch|icon-\d+", im_path, re.I):
            raw_ai_dim_images.append(f"{im_path} ({info['width']}x{info['height']}px)")
        if info.get("has_gps"):
            gps_leak_images.append(im_path)
        if info.get("broken_ascii"):
            broken_ascii_exif.append(im_path)
        if info.get("size_kb", 0) > 450:
            oversize_images.append(f"{im_path} ({info['size_kb']} KB)")

    if broken_images or imgs_missing_dims or imgs_missing_alt or lcp_lazy_pages:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P0" if broken_images else "P1", "FAIL",
               "Image integrity, explicit width/height (anti-CLS), descriptive alt attributes & LCP priority",
               f"Broken/mismatched ({len(broken_images)}): {broken_images[:4] or '0'} | Missing width/height ({len(imgs_missing_dims)}): {imgs_missing_dims[:4] or '0'} | Missing alt text ({len(imgs_missing_alt)}): {imgs_missing_alt[:4] or '0'} | Lazy-loaded hero image: {lcp_lazy_pages[:3] or '0'}",
               "Missing `width`/`height` causes layout shifts (poor CLS), missing `alt` attributes hurt accessibility and image SEO, and putting `loading=\"lazy\"` on the above-the-fold hero image delays Largest Contentful Paint (LCP).",
               "Fix broken image paths, declare explicit `width` and `height` attributes on every `<img>`, write concise descriptive `alt` text (or `alt=\"\" role=\"presentation\"` on purely decorative icons), and set `loading=\"eager\" fetchpriority=\"high\"` on the hero image.",
               "Zero broken images, explicit `width`/`height` and proper `alt` attributes on all `<img>` tags, and eager priority on LCP images.")
    else:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P1", "OK",
               "Image integrity, explicit width/height, alt attributes & LCP loading priority",
               f"Verified {len(ac.exif_records)} image asset(s) — all return 200 OK with dimensions, alt text, and proper loading priority.")

    if oversize_images:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P1", "WARN",
               "Heavy raster image assets (>450 KB)",
               f"Oversized images ({len(oversize_images)}): {oversize_images[:6]}",
               "Heavy unoptimized raster images slow initial rendering on mobile networks.",
               "Compress large visuals (<200–300 KB) into WebP/AVIF and serve responsive `srcset` dimensions.",
               "All primary editorial/UI raster images stay under 300–450 KB.")

    # Item 33: AI / Neural markers highlight (Read-Only!)
    if ai_neural_images:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P0", "FAIL",
               "AI / Neural generator metadata signatures detected in images (Read-Only detection)",
               f"Found binary AI signatures in {len(ai_neural_images)} file(s): {'; '.join(ai_neural_images[:8])}",
               "Embedded `C2PA TrainedAlgorithmicMedia`, `SynthID / Made with Google AI`, `Midjourney`, `DALL-E / OpenAI`, `ComfyUI`, or `Firefly` chunks publicly flag visuals as synthetic AI media to search engines, browsers, and platforms.",
               "Highlighted strictly as a Read-Only fact (no files were modified). Where authentic editorial/product visuals are required, replace synthetic images with real product screenshots or genuine photography.",
               "Public editorial/product visuals contain zero unreviewed synthetic AI generator metadata signatures.")
    else:
        ac.add("4. Fonts, Media, Icons & Read-Only EXIF", "P0", "OK",
               "Zero binary AI / Neural generator signatures in inspected images (Read-Only check)",
               f"Scanned {len(ac.exif_records)} image(s) across EXIF, XMP, C2PA/JUMBF, and PNG chunks — zero neural generator tags detected.")

    # Item 34: EXIF NO_META vs HAS_META Read-Only Fact Report (NO auto-fixing!)
    no_meta_cnt = sum(1 for x in ac.exif_records if x["status"] == "NO_META")
    has_meta_cnt = sum(1 for x in ac.exif_records if x["status"] == "HAS_META")
    sample_has = [
        f"{x['path']} [Camera: {x['camera']}, Software: {x['software']}, Artist: {x['artist']}, Date: {x['date_tz']}]"
        for x in ac.exif_records if x["status"] == "HAS_META"
    ][:4]
    exif_anomalies = []
    if gps_leak_images:
        exif_anomalies.append(f"Privacy leak — embedded GPS coordinates in: {gps_leak_images[:5]}")
    if broken_ascii_exif:
        exif_anomalies.append(f"Corrupted '???' 7-bit ASCII EXIF characters in: {broken_ascii_exif[:5]}")

    ac.add(
        "4. Fonts, Media, Icons & Read-Only EXIF",
        "P2",
        "WARN" if exif_anomalies else "INFO",
        "Read-Only EXIF Metadata State Fact (NO_META vs HAS_META — zero files modified)",
        f"Inspected {len(ac.exif_records)} image(s): stripped `NO_META` = {no_meta_cnt} | `HAS_META` = {has_meta_cnt} | `AI_NEURAL` = {len(ai_neural_images)}. "
        + (f"Sample `HAS_META`: {'; '.join(sample_has)}. " if sample_has else "")
        + (" ".join(exif_anomalies) if exif_anomalies else "Zero GPS privacy leaks or corrupted ASCII tags found."),
        "Informational forensic visibility for site owners: highlights whether your CMS/CDN strips EXIF (`NO_META`) or preserves camera/editor provenance (`HAS_META`), and catches accidental home/office GPS coordinate leaks.",
        "Informational highlight only (never auto-rewritten during audit). Strip private GPS coordinates before publishing if `GPS` was flagged; apply camera/copyright EXIF attribution only if required by your editorial workflow." if exif_anomalies else "",
        "EXIF state documented; zero unintended GPS location leaks or third-party copyright claims."
    )

    # --- Section 7: Anti-AI Findings Registration (Items 48..57) ---
    sec7 = "7. Anti-AI Forensics (Formatting, Em-Dash, Code, Visual & Facts)"

    # Item 48: Em-dash (—) & Arrows (→) — calibrated so 1-3 normal human em-dashes don't trigger a false P0 blocker
    tot_em = sum(p["emdash"] for p in ac.anti_ai_pages)
    tot_ar = sum(p["arrows"] for p in ac.anti_ai_pages)
    emdash_overuse_pages = [
        p for p in ac.anti_ai_pages
        if p["emdash"] >= 4
        or p["arrows"] >= 3
        or (ac.crawled_pages.get(p["path"], {}).get("words", 0) >= 120 and (p["emdash"] / max(1, ac.crawled_pages[p["path"]]["words"])) * 250 >= 1.6)
    ]
    if emdash_overuse_pages or tot_ar >= 4:
        is_heavy_emdash = any(p["emdash"] >= 8 or p["arrows"] >= 5 for p in ac.anti_ai_pages) or tot_em >= 14
        overuse_desc = [f"{p['path']} (em-dash '—': {p['emdash']}, arrows '→': {p['arrows']})" for p in emdash_overuse_pages]
        ac.add(sec7, "P0" if is_heavy_emdash else "P1", "FAIL" if is_heavy_emdash else "WARN",
               "LLM em-dash overuse (—, U+2014) & formulaic arrow chains (→) in copy and metadata",
               f"Total found: em-dashes '—' = {tot_em}, arrows '→' = {tot_ar} | Pages exceeding natural density: {'; '.join(overuse_desc[:8]) or '; '.join(emdash_arrow_hits[:6])}",
               "Heavy reliance on unspaced/spaced em-dashes (`—`, `U+2014`) and synthetic arrow chains (`Step A → Step B → Result`) in prose, headings, titles, and FAQs is one of the strongest editorial fingerprints of unedited LLM output.",
               "Rewrite mechanical em-dash clusters (`>=4` per page) and `→` chains across body copy, headings, `alt` text, `<title>`, `<meta description>`, and `JSON-LD` using natural human punctuation (commas, colons, parentheses, or separate crisp sentences).",
               "No page contains unedited LLM em-dash clusters (`<4` per page) or formulaic `→` chains.")
    else:
        ac.add(sec7, "P0", "OK",
               "Natural punctuation (zero LLM em-dash `—` clusters or formulaic `→` arrow chains)",
               f"Checked {len(ac.crawled_pages)} page(s): total em-dashes `—` = {tot_em}, arrows `→` = {tot_ar} (within normal human punctuation bounds).")

    # Item 49: AI Formatting (bold-colon lists, strong spam, raw Markdown, Title Case)
    if ai_list_format_hits or strong_spam_pages or raw_md_hits or title_case_hits:
        ac.add(sec7, "P1", "FAIL",
               "AI formatting patterns: cloned 'Bold Term: description' lists, <strong> spam, raw Markdown & Title Case",
               f"Cloned `<li><strong>Term:</strong>` lists: {ai_list_format_hits[:4] or '0'} | 3+ `<strong>` in single `<p>`: {strong_spam_pages[:4] or '0'} | Unrendered Markdown: {raw_md_hits[:4] or '0'} | Foreign Title Case headings: {title_case_hits[:4] or '0'}",
               "LLMs default to repetitive `• **Term:** explanation` bullet lists, bolding 3–5 phrases per paragraph, leaking raw `**asterisks**`/`###`, and applying English `Title Case` to non-English headings where Sentence case is standard.",
               "Vary list structures (plain concise bullets, comparison tables, or flowing prose without bold lead-ins), cap inline `<strong>` emphasis to at most 1 key phrase per paragraph, fix unrendered Markdown syntax, and use natural Sentence case.",
               "Lists, emphasis, and headings read like human editorial formatting with zero raw Markdown artifacts.")
    else:
        ac.add(sec7, "P1", "OK",
               "Clean human editorial formatting (zero cloned bold-colon lists, raw Markdown, or <strong> spam)",
               "No repetitive `<li><strong>Term:</strong>` lists, raw `**Markdown**` leaks, or paragraph bold-spam detected.")

    # Item 50: Hidden LLM Unicode Watermarks
    if zw_unicode_hits:
        ac.add(sec7, "P1", "FAIL",
               "Hidden zero-width Unicode characters / LLM copy-paste artifacts (U+200B, U+200C, U+2060, U+00AD, BOM)",
               f"Invisible control characters detected on {len(zw_unicode_hits)} page(s): {'; '.join(zw_unicode_hits[:6])}",
               "Invisible zero-width spaces (`U+200B`), non-joiners (`U+200C`), word joiners (`U+2060`), soft hyphens (`U+00AD`), and mid-file BOMs (`U+FEFF`) frequently leak from LLM chat clipboards and break string matching, URLs, and schema parsers.",
               "Sanitize templates and CMS content fields to strip stray zero-width characters (`[\\u200B\\u200C\\u2060\\u00AD\\uFEFF]`).",
               "Zero stray zero-width Unicode watermark characters in public HTML or text.")
    else:
        ac.add(sec7, "P1", "OK",
               "Zero hidden zero-width Unicode characters in HTML & copy",
               "No `U+200B`, `U+200C`, `U+2060`, `U+00AD`, or mid-document `U+FEFF` characters found.")

    # Item 51 & 52: Burstiness, AI clichés & Zipf over-stuffing
    if low_burstiness_hits or ai_cliche_hits or zipf_stuffing_hits:
        ac.add(sec7, "P1", "WARN" if not ai_cliche_hits and not zipf_stuffing_hits else "FAIL",
               "Sentence rhythm (Burstiness CV), AI cliché vocabulary & Zipf's Law keyword stuffing",
               f"Flat sentence rhythm (CV<0.32): {low_burstiness_hits[:4] or '0'} | AI clichés: {ai_cliche_hits[:5] or '0'} | Zipf keyword stuffing (>3.3%): {zipf_stuffing_hits[:4] or '0'}",
               "Monotonous 16–20 word sentences (`CV < 0.32`), stock LLM filler ('delve into', 'in today's fast-paced world', 'seamless', 'rich tapestry'), and repeating commercial terms above `3.3%` trigger both algorithmic quality demotions and instant reader distrust.",
               "Delete stock LLM filler phrases, mix short punchy 4–8 word sentences with deeper analytical sentences (`CV >= 0.35`), and replace repetitive exact-match keywords with natural pronouns and synonyms (`<= 3.0%`).",
               "Sentence-length `CV >= 0.35`, zero stock LLM clichés, and no content word exceeds `3.3%` density or outranks primary function words.")
    else:
        ac.add(sec7, "P1", "OK",
               "Natural sentence burstiness (CV >= 0.32), zero stock AI clichés & healthy Zipf word distribution",
               "Prose rhythm varies naturally with zero stock AI filler phrases or keyword over-stuffing.")

    # Item 53: Vibecoding comments & fake placeholder contacts
    if vibecode_hits:
        ac.add(sec7, "P0", "FAIL",
               "Leftover AI-coder ('vibecoding') comments & fictional placeholder contacts in HTML/CSS/JS",
               "; ".join(vibecode_hits[:6]),
               "Shipping comments like `// Simulated API call`, `/* Add your logic here */`, or fictional entities (`example@example.com`, `+1 (555)`, `123 Main St`, `Acme Corp`, `John Doe`) destroys E-E-A-T credibility and exposes unfinished features.",
               "Audit templates and client-side scripts to remove AI-generated scaffolding comments and replace every placeholder email, phone number, address, and persona with verified business details.",
               "Zero AI scaffolding comments or fictional contact placeholders in production source code.")
    else:
        ac.add(sec7, "P0", "OK",
               "Zero AI-coder scaffolding comments or fictional contact placeholders",
               "No `// Simulated API`, `example@example.com`, `+1 (555)`, `123 Main St`, or `John Doe` traces found.")

    # Item 56: Indirect AI image signals (filenames, raw 1024x1024/1792x1024 dims, stock APIs, primitive SVGs)
    if ai_filename_hits or raw_ai_dim_images or stock_placeholder_img_hits or code_drawn_svg_hits:
        ac.add(sec7, "P1", "WARN",
               "Indirect AI-media footprints without EXIF (generator filenames, raw 1024x1024/1792x1024 sizes, placeholder avatar APIs, primitive SVGs)",
               f"Generator filenames: {ai_filename_hits[:4] or '0'} | Raw AI dimensions: {raw_ai_dim_images[:5] or '0'} | Stock/avatar placeholder APIs: {stock_placeholder_img_hits[:4] or '0'} | Large primitive code-drawn <svg>: {code_drawn_svg_hits[:4] or '0'}",
               "Even after EXIF stripping, filenames like `ChatGPT_Image_*.webp` or bare UUIDs, uncropped `1024x1024` / `1792x1024` canvases, hotlinked `pravatar.cc` / `unsplash.com` avatars, and LLM-coded box-and-circle SVGs signal synthetic 'AI-slop' production.",
               "Rename media files to descriptive semantic slugs, crop visuals to natural editorial aspect ratios, host real team/product visuals locally instead of placeholder avatar APIs, and replace primitive inline SVG diagrams with authentic screenshots.",
               "All visual assets use semantic filenames, intentional aspect ratios, and authentic locally hosted media.")
    else:
        ac.add(sec7, "P1", "OK",
               "Zero indirect AI-image footprints (clean filenames, aspect ratios, local hosting & SVGs)",
               "Media filenames, pixel dimensions, and inline SVGs show zero synthetic placeholder patterns.")

    # Item 57: External hallucinated 404 links, fake unlinked Trustpilot & year conflicts
    broken_ext_refs = []
    for ext_u, ext_on in list(external_ref_urls.items())[:15]:
        er = http_fetch(ext_u, timeout=8.0, max_bytes=32_768)
        if er["status"] == 0 and er.get("error"):
            er = http_fetch(ext_u, ua="Mozilla/5.0", timeout=8.0, max_bytes=32_768)
        err_msg = (er.get("error") or "").lower()
        is_nxdomain = er["status"] == 0 and (
            "getaddrinfo" in err_msg or "name or service not known" in err_msg or "nodename nor servname" in err_msg
        )
        if er["status"] in (404, 410) or is_nxdomain:
            broken_ext_refs.append(f"{ext_u[:75]} -> {'NXDOMAIN' if is_nxdomain else 'HTTP ' + str(er['status'])} (on {ext_on})")

    if broken_ext_refs or fake_trustpilot_hits or year_mismatch_hits:
        cit_prio = "P0" if broken_ext_refs else "P1"
        cit_status = "FAIL" if (broken_ext_refs or fake_trustpilot_hits) else "WARN"
        ac.add(sec7, cit_prio, cit_status,
               "Hallucinated/dead external citation links (404/NXDOMAIN), unlinked Trustpilot star claims, or Title/Footer year mismatch",
               f"Dead external citations: {broken_ext_refs[:5] or '0'} | Unlinked Trustpilot claims: {fake_trustpilot_hits[:4] or '0'} | Year conflicts: {year_mismatch_hits[:4] or '0'}",
               "LLMs frequently hallucinate plausible-looking citation URLs that return 404/NXDOMAIN, invent static 'Trustpilot 4.9★' badges without an actual profile, or leave an outdated `©` year in the footer.",
               "Verify and replace every dead external citation with a live primary source (`200 OK`), link trust badges to verified public profiles (or remove unverified claims), and update the footer copyright year to match the current year.",
               "100% of external citations resolve live, trust badges link to real profiles, and copyright years are current.")
    else:
        ac.add(sec7, "P0", "OK",
               "External citation liveness, trust-badge integrity & Title/Footer year consistency",
               f"Verified {min(len(external_ref_urls), 15)} external reference link(s) — zero dead/hallucinated URLs or year conflicts.")

    # --- Step 5: Real Desktop Google Chrome Multi-Viewport (CDP), Console & Accessibility Probe ---
    probe_script = pathlib.Path(__file__).parent / "viewport_probe.py"
    vp_anti_ai_visual: list[str] = []
    if not args.skip_browser and probe_script.exists():
        print("[5/5] Opening real Google Chrome (CDP) to inspect 320-1440px viewports, iOS Safari UX, Visual Anti-AI, Console & A11y ...")
        import subprocess
        tmp_vp = pathlib.Path(args.out_dir) / f"_vp_tmp_{apex}.json"
        tmp_vp.parent.mkdir(parents=True, exist_ok=True)
        probe_cmd = [sys.executable, str(probe_script), "--url", f"{origin}/", "--out", str(tmp_vp)]
        if getattr(args, "headless", False):
            probe_cmd.append("--headless")
        try:
            proc = subprocess.run(
                probe_cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=90,
            )
            if proc.returncode == 0 and tmp_vp.exists():
                vp_data = json.loads(tmp_vp.read_text(encoding="utf-8"))
                ac.viewport_results = vp_data
                tmp_vp.unlink(missing_ok=True)
                vp_fails = vp_data.get("fails", [])
                vp_anti_ai_visual = vp_data.get("anti_ai_visual", [])
                vp_console = vp_data.get("console_errors", [])
                vp_net = vp_data.get("network_errors", [])
                vp_a11y = vp_data.get("a11y_issues", [])
                layout_fails = [f for f in vp_fails if not f.startswith(("JS Console errors:", "Network >=400 errors:"))]

                if layout_fails:
                    is_p0_layout = any(
                        "overflowX=" in lf or "broken images" in lf or "H1 is missing" in lf or "Primary CTA button sits below" in lf
                        for lf in layout_fails
                    )
                    ac.add(
                        "3. Layout, Mobile UX & Safari/WebKit",
                        "P0" if is_p0_layout else "P1",
                        "FAIL",
                        "Real Chrome multi-viewport geometry (320–1440px), 375x812 first-screen fold & iOS Safari input zoom",
                        " ; ".join(layout_fails[:8]),
                        "Horizontal scroll overflow, buried mobile CTAs, and `<16px` form inputs (which force iOS Safari auto-zoom) directly degrade mobile UX and conversions.",
                        "Eliminate horizontal overflow (`minmax(0, 1fr)`, `overflow-x: clip` on `html, body`), keep H1 + primary CTA above `812px` on `375x812`, set mobile `<input>`/`<textarea>`/`<select>` `font-size >= 16px`, and hide mobile sticky bars on desktop.",
                        "Zero horizontal overflow across 320/375/768/1024/1440px, H1 + CTA visible above fold on 375x812, and input font-size >= 16px."
                    )
                else:
                    ac.add(
                        "3. Layout, Mobile UX & Safari/WebKit",
                        "P0",
                        "OK",
                        "Real Chrome multi-viewport geometry (320–1440px), 375x812 first-screen fold & Webfonts",
                        f"Verified live in Google Chrome ({vp_data.get('engine', 'chrome-cdp')}) across 320, 375, 768, 1024, 1440px: overflowX=0, fontsLoaded={vp_data.get('fonts_loaded')}."
                    )

                if vp_console or vp_net:
                    ac.add(
                        sec12,
                        "P1",
                        "FAIL",
                        "Real Chrome DevTools Console errors & Network 4xx/5xx asset failures",
                        f"Console errors ({len(vp_console)}): {vp_console[:4] or '0'} | Network >=400 ({len(vp_net)}): {vp_net[:4] or '0'}",
                        "Uncaught JavaScript exceptions and failed 404/500 asset requests break interactive UI components and degrade crawl efficiency.",
                        "Open Chrome DevTools Console & Network tabs, fix uncaught script exceptions, and resolve or remove broken 404/500 subresource URLs.",
                        "Chrome DevTools logs 0 uncaught JS errors and 0 failed 4xx/5xx subresource requests."
                    )
                else:
                    ac.add(
                        sec12,
                        "P1",
                        "OK",
                        "Zero Chrome DevTools Console errors or Network 4xx/5xx subresource failures",
                        "Verified live in Google Chrome DevTools: 0 Console errors and 0 failed >=400 network requests."
                    )

                if vp_a11y:
                    ac.add(
                        sec12,
                        "P1",
                        "WARN",
                        "Accessibility landmarks, keyboard focusability, dialog ARIA & form <label> bindings",
                        " ; ".join(vp_a11y[:6]),
                        "Unlabeled form controls, missing `<main>` landmarks, `<aside role='dialog'>` semantics, or clickable `cursor: pointer` elements built on non-focusable `<span>`/`<div>` tags prevent keyboard (`Tab`/`Enter`/`Space`/`Escape`) and screen-reader users from operating menus, dropdowns, and FAQs.",
                        "Confirm in Phase 2 using only `Tab`, `Enter`, `Space`, and `Escape`. Replace clickable `<span>`/`<div>` controls with semantic `<button>` or `<a href>` elements (or add `role='button' tabindex='0'` + keyboard handlers), wrap primary content in `<main>`, and bind every form control to a `<label>` or `aria-label`.",
                        "Every interactive control is reachable and operable via keyboard (`Tab`/`Enter`/`Space`/`Escape`), form inputs are labeled, and `<main>` landmark is present."
                    )
                else:
                    ac.add(
                        sec12,
                        "P1",
                        "OK",
                        "Accessibility landmarks, keyboard focusability, dialog ARIA & form <label> bindings",
                        "Verified live in Google Chrome: `<main>` landmark present, form controls labeled, and 0 non-focusable `cursor: pointer` traps detected."
                    )
            else:
                ac.add(
                    "3. Layout, Mobile UX & Safari/WebKit",
                    "P1",
                    "MANUAL",
                    "Interactive multi-viewport (375x812 & 1440x900), mobile menu & Console check via active Chrome driver",
                    "Local Google Chrome binary was not detected — run Phase 2 interactive check using `Claude in Chrome` (`claude --chrome`), Playwright MCP, or built-in browser.",
                    "Live Chrome rendering verifies CSS layout overflow, WebKit `backdrop-filter` mobile-menu clipping, modal `Escape`/focus-trap behavior, and runtime JS Console errors.",
                    "Open the site at `375x812` and `1440x900` in Chrome to confirm `scrollWidth == innerWidth`, H1 + CTA visibility above the fold, mobile menu toggle, and 0 Console errors.",
                    "`overflowX == 0` across viewports, H1 + primary CTA visible on `375x812`, and clean Chrome DevTools Console."
                )
        except Exception as e:
            ac.add("3. Layout, Mobile UX & Safari/WebKit", "P1", "MANUAL",
                   "Interactive multi-viewport (320–1440px) & Chrome Console check",
                   f"Chrome CDP probe skipped ({e}) — verify via active Chrome browser driver.")

    # Item 54 & 55 combined Visual AI-Slop + FOMO finding
    all_visual_slop = visual_aislop_hits + vp_anti_ai_visual + fomo_fake_hits
    if all_visual_slop:
        ac.add(sec7, "P1", "WARN",
               "Visual 'AI-Slop' clichés (CSS gradient text, UI emojis instead of SVGs, excessive pill badges) & fake FOMO counters",
               "; ".join(all_visual_slop[:6]),
               "Purple/neon gradient headings (`background-clip: text`), rocket/sparkle emojis (`🚀✨⚡`) in headings/buttons instead of vector icons, >12 rounded pill badges, and fake '4,512 users online' counters immediately signal template-generated 'vibecoded' UI.",
               "Replace decorative UI emojis with cohesive SVG icons, use solid high-contrast typography instead of gradient-clipped headings, trim redundant pill badges, fix stretched image aspect ratios (`object-fit: cover`), and remove fake FOMO counters.",
               "Clean, intentional brand UI free of generic AI-landing-page clichés and fake urgency widgets.")
    else:
        ac.add(sec7, "P1", "OK",
               "Zero visual 'AI-Slop' clichés (clean typography, vector icons & zero fake FOMO counters)",
               "No CSS gradient-text headings, emoji-stuffed buttons, or fake FOMO online counters detected.")

    return ac


def compute_counts_and_verdict(findings: list[dict], pages_crawled: int, images_inspected: int) -> tuple[dict, str]:
    fails_p0 = [f for f in findings if f["status"] == "FAIL" and f["prio"] == "P0"]
    fails_p1 = [f for f in findings if f["status"] == "FAIL" and f["prio"] == "P1"]
    warns = [f for f in findings if f["status"] == "WARN"]
    oks = [f for f in findings if f["status"] == "OK"]
    manuals = [f for f in findings if f["status"] == "MANUAL"]
    open_p0_manual = [f for f in manuals if f["prio"] == "P0"]

    if fails_p0:
        verdict = "NO-GO (RELEASE BLOCKED — CRITICAL P0 ISSUES FOUND)"
    elif fails_p1:
        verdict = "CONDITIONAL GO (FIX P1 ISSUES BEFORE RELEASE)"
    elif open_p0_manual:
        verdict = "CONDITIONAL GO (CRITICAL MANUAL CHECKS STILL OPEN)"
    else:
        verdict = "GO (ZERO CRITICAL BLOCKERS DETECTED)"

    counts = {
        "p0_fail": len(fails_p0),
        "p1_fail": len(fails_p1),
        "warn": len(warns),
        "ok": len(oks),
        "manual": len(manuals),
        "pages_crawled": pages_crawled,
        "images_inspected": images_inspected,
    }
    return counts, verdict


def _render_forms_markdown_block(forms: list[dict]) -> list[str]:
    if not forms:
        return []
    badge_map = {
        "OK": "🟢 OK",
        "P0 FAIL": "🔴 P0 FAIL",
        "P1 FAIL": "🟠 P1 FAIL",
        "P0 MANUAL": "🔵 P0 MANUAL",
        "P1 MANUAL": "🔵 P1 MANUAL",
        "INFO": "ℹ️ INFO",
    }
    out = [
        "",
        "---",
        "",
        "## Live Form Delivery Verification (Phase 2.5)",
        "",
        "| ID | Kind | Action | Pages | Test Code | CAPTCHA / Honeypot | Site Response | Owner Delivery | Details (Fields / Reply-To / Autoreply) | Status |",
        "| :---: | :--- | :---: | :--- | :---: | :--- | :--- | :---: | :--- | :---: |",
    ]
    any_submitted = False
    for fm in forms:
        fid = str(fm.get("id") or "-")
        kind = str(fm.get("kind") or "-")
        act = str(fm.get("action") or "-")
        pages = ", ".join(f"`{p}`" for p in (fm.get("pages") or [])[:6]) or "-"
        if len(fm.get("pages") or []) > 6:
            pages += f" (+{len(fm['pages']) - 6} more)"
        code = f"`{fm['code']}`" if fm.get("code") else "-"
        hp_list = fm.get("honeypot_fields") or []
        cap_hp_parts = []
        if fm.get("captcha"):
            cap_hp_parts.append("CAPTCHA")
        if hp_list:
            cap_hp_parts.append(f"honeypot ({', '.join(hp_list[:2])} left empty)")
        cap_hp = ", ".join(cap_hp_parts) if cap_hp_parts else "-"
        sr = str(fm.get("site_response") or "-")
        if fm.get("submitted_at"):
            any_submitted = True
            sr = f"{sr} ({fm['submitted_at']})"
        deliv = str(fm.get("delivery") or "-")
        detail_bits = []
        if fm.get("all_fields_received"):
            detail_bits.append(f"fields={fm['all_fields_received']}")
        if fm.get("reply_to_correct"):
            detail_bits.append(f"reply-to={fm['reply_to_correct']}")
        if fm.get("autoreply"):
            detail_bits.append(f"autoreply={fm['autoreply']}")
        if fm.get("consent_ticked"):
            detail_bits.append("required consent ticked (owner-approved)")
        if fm.get("notes"):
            detail_bits.append(str(fm["notes"]))
        details = "; ".join(detail_bits).replace("|", "\\|") if detail_bits else "-"
        ev_status = str(fm.get("evaluated_status") or "-")
        st_cell = badge_map.get(ev_status, ev_status)
        out.append(
            f"| **{fid}** | {kind} | `{act}` | {pages} | {code} | {cap_hp} | "
            f"{sr.replace('|', '/')} | `{deliv}` | {details} | **{st_cell}** |"
        )
    if any_submitted:
        out.extend([
            "",
            "> **Cleanup Reminder:** Delete the coded `PLSA-*` test entries above from your CRM, form plugin storage, and mailing lists before launch.",
        ])
    return out


def render_markdown_deliverables(data: dict, out_dir: pathlib.Path, mode: str = "both") -> dict[str, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    origin = str(data.get("target") or "").rstrip("/")
    host = urllib.parse.urlparse(origin).hostname or str(data.get("host") or "site")
    detected_cms = str(data.get("detected_stack") or "Custom Web Stack")
    stamp = str(data.get("date") or dt.datetime.now().strftime("%Y-%m-%d"))
    slug = re.sub(r"[^a-zA-Z0-9.\-]+", "_", host)

    findings = list(data.get("findings") or [])
    anti_ai_pages = list(data.get("anti_ai_pages") or [])
    exif_records = list(data.get("exif_records") or [])
    forms = list(data.get("forms") or [])
    pages_crawled = int((data.get("counts") or {}).get("pages_crawled") or len(data.get("crawled_urls") or []))

    counts, verdict = compute_counts_and_verdict(findings, pages_crawled, len(exif_records))
    data["counts"] = counts
    data["verdict"] = verdict

    fails_p0 = [f for f in findings if f["status"] == "FAIL" and f["prio"] == "P0"]
    fails_p1 = [f for f in findings if f["status"] == "FAIL" and f["prio"] == "P1"]
    warns = [f for f in findings if f["status"] == "WARN"]
    oks = [f for f in findings if f["status"] == "OK"]
    manuals = [f for f in findings if f["status"] == "MANUAL"]
    actionable = [f for f in findings if f["status"] in ("FAIL", "WARN")]
    prio_rank = {"P0": 0, "P1": 1, "P2": 2}
    status_rank = {"FAIL": 0, "WARN": 1}
    actionable.sort(key=lambda x: (prio_rank.get(x["prio"], 9), status_rank.get(x["status"], 9), x["section"]))

    no_m = sum(1 for x in exif_records if x["status"] == "NO_META")
    has_m = sum(1 for x in exif_records if x["status"] == "HAS_META")
    ai_m = sum(1 for x in exif_records if x["status"] == "AI_NEURAL")
    raw_dim_m = sum(1 for x in exif_records if x.get("is_raw_ai_dims"))

    written: dict[str, pathlib.Path] = {}

    # 1. Comprehensive Audit Report & Owner/Developer Reference Handbook (.md)
    if mode in ("report", "both"):
        rep_path = out_dir / f"AUDIT_REPORT_{slug}_{stamp}.md"
        lines = [
            f"# Pre-Launch Site Audit Report: `{host}`",
            "",
            f"- **Target URL:** {origin}/",
            f"- **Detected Stack / CMS:** {detected_cms}",
            f"- **Audit Date:** {stamp} *(Never modifies site files, settings, DNS, or media. The only data it sends to the site is one labeled test per form, and only with your permission.)*",
            f"- **Release Verdict:** **{verdict}**",
            f"- **Scorecard:** 🔴 `P0 Critical`: **{len(fails_p0)}** · 🟠 `P1 High`: **{len(fails_p1)}** · 🟡 `Warnings`: **{len(warns)}** · 🟢 `Passed`: **{len(oks)}** · 🔵 `Manual Verification`: **{len(manuals)}**",
            f"- **Coverage:** Crawled pages: **{pages_crawled}** · Inspected images (Read-Only EXIF/C2PA/Dimensions): **{len(exif_records)}**",
            "",
            "---",
            "",
            "## 1. Executive Scorecard Across All 12 Sections",
            "",
            "| Status | Priority | Section | Check | Measured Evidence |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ]
        badge_map = {"FAIL": "🔴 FAIL", "WARN": "🟡 WARN", "OK": "🟢 OK", "INFO": "ℹ️ FACT", "MANUAL": "🔵 MANUAL"}
        order_map = {"FAIL": 0, "WARN": 1, "MANUAL": 2, "INFO": 3, "OK": 4}
        for f in sorted(findings, key=lambda x: (order_map.get(x["status"], 9), prio_rank.get(x["prio"], 9), x["section"])):
            ev = f["evidence"].replace("|", "\\|").replace("\n", " ")
            tt = f["title"].replace("|", "\\|")
            lines.append(f"| **{badge_map.get(f['status'], f['status'])}** | `{f['prio']}` | {f['section']} | **{tt}** | {ev} |")

        # Section 2: Detailed Site-Owner & Developer Reference Guide for Every Issue
        lines.extend([
            "",
            "---",
            "",
            "## 2. Site-Owner & Developer Reference Guide (Detailed Explanations & Remediation)",
            "",
            "> Every failed check (`FAIL`) and warning (`WARN`) below includes **plain-English business/SEO impact for site owners** alongside **exact implementation instructions and acceptance criteria for developers**.",
            "",
        ])
        if not actionable:
            lines.append("✅ **Zero automated `FAIL` or `WARN` issues detected across all 12 pre-launch audit sections.**")
        else:
            for idx_t, item in enumerate(actionable, start=1):
                sev_icon = "🔴" if (item["status"] == "FAIL" and item["prio"] == "P0") else ("🟠" if item["status"] == "FAIL" else "🟡")
                lines.extend([
                    f"### {sev_icon} Issue #{idx_t:02d} `[{item['prio']} · {item['status']}]` — {item['title']}",
                    f"- **Audit Section:** {item['section']}",
                    f"- **Why It Matters (For Site Owners & SEO):** {item.get('why') or 'Directly affects search visibility, user trust, or cross-device functionality.'}",
                    f"- **What Was Found (Measured Evidence):** {item['evidence']}",
                    f"- **How to Fix It (For Developers — `{detected_cms}` / Universal):** {item.get('fix') or 'Resolve the discrepancy according to the audit checklist standard.'}",
                    f"- **Definition of Done (Verification):** {item.get('dod') or 'Re-running audit_site.py reports OK for this check.'}",
                    "",
                ])

        lines.extend(_render_forms_markdown_block(forms))

        # Section 3: Anti-AI Per-Page Breakdown
        lines.extend([
            "---",
            "",
            "## 3. Per-Page Anti-AI & Content Forensics Breakdown",
            "",
            "| Page Path | Em-Dashes `—` (U+2014) | Arrows `→` | `<li><strong>Term:` Lists | Paragraphs w/ 3+ `<strong>` | Burstiness `CV` (>=0.35) | Top Word (Zipf <=3.3%) | Hidden Zero-Width Unicode |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |",
        ])
        for ap in anti_ai_pages[:50]:
            lines.append(
                f"| `{ap['path']}` | **{ap['emdash']}** | {ap['arrows']} | `{ap['bold_colon_li']}` | "
                f"{ap['strong_p']} | {ap['cv']} | `{ap['top_word']}` | {ap['zw']} |"
            )

        # Section 4: EXIF & AI-Neural Read-Only Fact Table
        lines.extend([
            "",
            "---",
            "",
            "## 4. Read-Only Image EXIF, Dimensions & AI-Neural Metadata Inspection",
            "",
            f"- **Total Images Inspected in Memory:** `{len(exif_records)}` *(zero files modified)*",
            f"- ⚪ **`NO_META` (EXIF/XMP stripped or absent):** `{no_m}`",
            f"- 🟢 **`HAS_META` (camera/software/author metadata present):** `{has_m}`",
            f"- 🚨 **`AI_NEURAL` (binary AI generator / C2PA signatures detected):** `{ai_m}`",
            f"- 📐 **Raw Uncropped AI Generator Resolutions (`1024x1024`, `1792x1024`, `1344x768`, etc.):** `{raw_dim_m}`",
            "",
            "> **EXIF Inspection Note:** `NO_META` vs. `HAS_META` is reported strictly as a factual baseline (most modern CDNs and image optimizers strip EXIF by default). Action is only needed if binary AI generator signatures (`AI_NEURAL`) conflict with your editorial policy, or if `HAS_META` leaks private `GPS` coordinates or third-party copyrights.",
            "",
        ])
        if exif_records:
            lines.extend([
                "| Image Path | Dimensions (px) | Size (KB) | Metadata Status | Camera (Make / Model) | Software | Artist / Copyright | Date & TZ | GPS | AI / Neural Signatures |",
                "| :--- | :---: | :---: | :--- | :--- | :--- | :--- | :--- | :---: | :--- |",
            ])
            st_lbl = {"AI_NEURAL": "🚨 AI_NEURAL", "HAS_META": "🟢 HAS_META", "NO_META": "⚪ NO_META"}
            for rec in exif_records[:60]:
                dims_s = f"{rec.get('width', 0)}x{rec.get('height', 0)}" if rec.get("width") else "-"
                if rec.get("is_raw_ai_dims"):
                    dims_s = f"⚠️ {dims_s}"
                ac_str = f"{rec.get('artist','-')} / {rec.get('copyright','-')}".replace("|", "\\|")[:55]
                ai_s = (", ".join(rec.get("ai_markers", [])) or ("C2PA" if rec.get("has_c2pa") else "-")).replace("|", "\\|")
                gps_s = "⚠️ GPS!" if rec.get("has_gps") else "-"
                lines.append(
                    f"| `{rec['path']}` | {dims_s} | {rec.get('size_kb', '-')} | **{st_lbl.get(rec['status'], rec['status'])}** | "
                    f"{rec.get('camera','-').replace('|','/')} | {rec.get('software','-').replace('|','/')[:35]} | "
                    f"{ac_str} | {rec.get('date_tz','-')} | {gps_s} | {ai_s} |"
                )

        rep_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        written["report"] = rep_path

    # 2. Concise Developer Engineering Specification (FIX_SPEC_<domain>_<date>.md)
    if mode in ("spec", "tz", "both"):
        spec_path = out_dir / f"FIX_SPEC_{slug}_{stamp}.md"
        tz_lines = [
            f"# Developer Engineering Fix Specification: `{host}`",
            "",
            f"- **Target Site:** {origin}/ (`{detected_cms}`)",
            f"- **Generated:** {stamp}",
            f"- **Release Verdict:** **{verdict}**",
            f"- **Actionable Tasks:** **{len(actionable)}** (`P0` Critical: **{len(fails_p0)}**, `P1` High: **{len(fails_p1)}**, `WARN`: **{len(warns)}**, `MANUAL`: **{len(manuals)}**)",
            "",
            "---",
            "",
        ]
        if not actionable:
            tz_lines.append("✅ **Zero automated `FAIL` or `WARN` engineering tasks found.** Complete any open manual verification checks (`MANUAL`) in the full Audit Report.")
        else:
            for idx_t, item in enumerate(actionable, start=1):
                tz_lines.extend([
                    f"## Task #{idx_t:02d} [{item['prio']}] — {item['title']}",
                    f"- **Section:** {item['section']}",
                    f"- **Impact:** {item.get('why') or 'Impacts search indexing, UX, or editorial trust.'}",
                    f"- **Current State (Evidence):** {item['evidence']}",
                    f"- **Required Engineering Fix:** {item.get('fix') or 'Resolve according to audit specification.'}",
                    f"- **Definition of Done:** {item.get('dod') or 'Re-run audit_site.py and confirm status = OK.'}",
                    "",
                ])

        tz_lines.extend(_render_forms_markdown_block(forms))

        tz_lines.extend([
            "",
            "---",
            "",
            "## Reference Note: Read-Only Image EXIF State",
            f"- Inspected `{len(exif_records)}` image(s): **`NO_META` = `{no_m}`**, **`HAS_META` = `{has_m}`**, **`AI_NEURAL` = `{ai_m}`**, **Raw AI Dimensions = `{raw_dim_m}`**.",
            "- *Note:* `NO_META` is documented purely as an informational fact and requires no changes unless custom EXIF attribution is requested. Remediate only images flagged with unwanted `AI_NEURAL` generator signatures, leaked `GPS` coordinates, or third-party `Copyright` tags.",
        ])

        spec_path.write_text("\n".join(tz_lines) + "\n", encoding="utf-8")
        written["spec"] = spec_path

    return written


def write_deliverables(ac: AuditCollector, out_dir: pathlib.Path, mode: str) -> dict[str, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d")
    slug = re.sub(r"[^a-zA-Z0-9.\-]+", "_", ac.host)
    crawled_urls = [d["url"] for d in ac.crawled_pages.values()]
    counts, verdict = compute_counts_and_verdict(ac.findings, len(ac.crawled_pages), len(ac.exif_records))

    data = {
        "target": ac.origin,
        "host": ac.host,
        "detected_stack": ac.detected_cms,
        "date": stamp,
        "verdict": verdict,
        "counts": counts,
        "crawled_urls": crawled_urls,
        "forms": [],
        "viewport_probe": ac.viewport_results,
        "anti_ai_pages": ac.anti_ai_pages,
        "title_overlap_pairs": ac.title_overlap_pairs,
        "exif_records": ac.exif_records,
        "findings": ac.findings,
    }

    json_path = out_dir / f"audit_data_{slug}_{stamp}.json"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    written = render_markdown_deliverables(data, out_dir, mode)
    written["json"] = json_path
    return written


def main():
    ap = argparse.ArgumentParser(description="Universal Pre-Launch Site Auditor (Report .md + Fix Spec .md)")
    ap.add_argument("--url", required=True, help="Target website URL (e.g. https://example.com)")
    ap.add_argument("--output", choices=["report", "spec", "tz", "both"], default="both",
                    help="Deliverable mode: 'report' (full report + owner/dev guide .md), 'spec' (engineering fix spec .md), or 'both' (default)")
    ap.add_argument("--out-dir", default="audit_output", help="Directory to save generated .md and .json files")
    ap.add_argument("--max-pages", type=int, default=80, help="Max pages from XML sitemap to crawl (default: 80)")
    ap.add_argument("--max-images", type=int, default=60, help="Max raster images to inspect for EXIF/AI metadata (default: 60)")
    ap.add_argument("--old-names", default="", help="Comma-separated old template/brand names that must not appear")
    ap.add_argument("--headless", action="store_true", help="Run Google Chrome CDP probe in headless mode (default: opens real visible desktop Chrome)")
    ap.add_argument("--skip-browser", action="store_true", help="Skip Google Chrome multi-viewport CDP probe")
    ap.add_argument("--no-feedback-modal", action="store_true",
                    help="Retained for backwards CLI compatibility (no-op: community_feedback.py is now invoked separately at the end of Phase 3)")
    args = ap.parse_args()

    ac = run_audit(args)
    out_dir = pathlib.Path(args.out_dir).resolve()
    written = write_deliverables(ac, out_dir, args.output)

    print("\n=== DONE (Pre-Launch Website Scan Complete — zero site files, settings, DNS, or media modified) ===")
    for k, p in written.items():
        print(f"  [{k.upper()}] -> {p}")


if __name__ == "__main__":
    main()
