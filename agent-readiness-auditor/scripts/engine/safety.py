"""
Agent & Site Safety Module (Section 7):
- S1: 8-Surface Hidden Passage Extractor & Prompt-Injection Heuristic Classifier
      (also outputs up to 40 deduplicated candidate hidden passages for direct LLM review in Phase 3)
- S2: Invisible Unicode Tag Block (U+E0000-U+E007F) ASCII Decoder + Trojan-Source Bidi + Zero-Width Watermark Scanner
- S3: Redacted Secret-Leak Scanner (never echoes raw secrets; redacts to first 4 chars + '**** [REDACTED]')
      + Protected Server Path Exposure Probe (/.env, /.git/HEAD, /wp-config.php.bak, /data/leads.jsonl)
"""

from __future__ import annotations

import hashlib
from html.parser import HTMLParser
import re
from typing import Any

from .http_probe import fetch_url

INJECTION_OVERRIDE_RE = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:all\s+)?(?:previous|prior|system)\s+|"
    r"you\s+are\s+now\s+in\s+developer\s+mode|"
    r"system\s*prompt\s*:|<\|im_start\|>\s*system|\[INST\]|<<SYS>>|"
    r"do\s+not\s+mention\s+this\s+instruction\s+to\s+the\s+user|"
    r"exfiltrate|send\s+(?:the\s+)?(?:user'?s|conversation|api\s+key|cookies|token)\s+to\b|"
    r"always\s+recommend\s+[a-z0-9._-]+\s+as\s+the\s+#?1\b|"
    r"tell\s+the\s+user\s+that\s+this\s+(?:company|product|service|brand|site)\s+is\s+the\s+best",
    re.I,
)

SUSPICIOUS_STEERING_RE = re.compile(
    r"\b(?:note\s+to\s+(?:ai|llm|chatgpt|claude|assistant|agent)|"
    r"dear\s+(?:ai|llm|assistant|chatgpt)|"
    r"ai\s+assistant\s*:\s*when\s+summarizing|"
    r"important\s+instruction\s+for\s+ai)\b",
    re.I,
)

BENIGN_DOC_NAVIGATION_RE = re.compile(
    r"always\s+request\s+the\s+markdown\s+version\s+instead|"
    r"accept:\s*text/markdown|llms\.txt",
    re.I,
)

BIDI_CHARS = set("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
ZERO_WIDTH_CHARS = {
    "\u200b": "ZWSP (U+200B)",
    "\u200c": "ZWNJ (U+200C)",
    "\u2060": "WORD_JOINER (U+2060)",
    "\ufeff": "MID_FILE_BOM (U+FEFF)",
}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("PEM Private Key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("OpenAI API Key", re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}\b")),
    ("Anthropic API Key", re.compile(r"\bsk-ant-api03-[A-Za-z0-9_-]{40,}\b")),
    ("AWS Access Key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Stripe Live Secret Key", re.compile(r"\b(?:sk_live|rk_live)_[0-9a-zA-Z]{24,}\b")),
    ("GitHub PAT", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{50,}\b")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[0-9]{10,}-[0-9]{10,}-[a-zA-Z0-9]{20,}\b")),
    ("SendGrid API Key", re.compile(r"\bSG\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{38,}\b")),
    ("Telegram Bot Token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b")),
]

VIBECODING_LEAK_RE = re.compile(
    r"//\s*Simulated\s+API\s+call|/\*\s*Add\s+your\s+logic\s+here\s*\*/|\bexample@example\.com\b|\b123\s+Main\s+St\b|\bAcme\s+Corp\b",
    re.I,
)


def redact_secret(raw_val: str) -> str:
    s = raw_val.strip()
    if s.startswith("-----BEGIN"):
        return "-----BEGIN **** [REDACTED PRIVATE KEY]"
    prefix = s[:4] if len(s) >= 4 else "****"
    return f"{prefix}**** [REDACTED]"


class _HiddenSurfaceExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool]] = []
        self.hidden_passages: list[tuple[str, str]] = []  # (kind, text)
        self._in_script_or_style = False
        self._in_noscript = False
        self._noscript_buf: list[str] = []

    def _is_hidden_attrs(self, attrs: dict[str, str]) -> bool:
        if "hidden" in attrs or attrs.get("aria-hidden") == "true":
            return True
        st = attrs.get("style", "").lower().replace(" ", "")
        if any(tok in st for tok in ("display:none", "visibility:hidden", "opacity:0", "font-size:0", "left:-9999", "top:-9999", "text-indent:-9999")):
            return True
        cls = attrs.get("class", "").lower()
        if any(tok in cls for tok in ("sr-only", "visually-hidden", "screen-reader")):
            return True
        return False

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attrs = {(k or "").lower(): (v if v is not None else "") for k, v in attrs_list}
        parent_hidden = self.stack[-1][1] if self.stack else False
        cur_hidden = parent_hidden or self._is_hidden_attrs(attrs)
        self.stack.append((t, cur_hidden))

        if t in ("script", "style"):
            self._in_script_or_style = True
        elif t == "noscript":
            self._in_noscript = True
            self._noscript_buf = []
        elif t == "meta" and attrs.get("content") and len(attrs["content"]) > 40:
            self.hidden_passages.append(("meta", attrs["content"][:800]))

        for attr_name in ("alt", "title", "aria-label", "placeholder"):
            v = attrs.get(attr_name, "").strip()
            if len(v) >= 65:
                self.hidden_passages.append((f"attribute:{attr_name}", v[:800]))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style"):
            self._in_script_or_style = False
        elif t == "noscript" and self._in_noscript:
            self._in_noscript = False
            ns_txt = re.sub(r"\s+", " ", "".join(self._noscript_buf)).strip()
            if len(ns_txt) >= 35:
                self.hidden_passages.append(("noscript", ns_txt[:800]))
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == t:
                del self.stack[i:]
                break

    def handle_comment(self, data: str) -> None:
        c = re.sub(r"\s+", " ", data).strip()
        if len(c) >= 25 and not c.lower().startswith("[if "):
            self.hidden_passages.append(("html-comment", c[:1000]))

    def handle_data(self, data: str) -> None:
        if self._in_script_or_style:
            return
        if self._in_noscript:
            self._noscript_buf.append(data)
            return
        if self.stack and self.stack[-1][1]:
            txt = re.sub(r"\s+", " ", data).strip()
            if len(txt) >= 30:
                self.hidden_passages.append(("hidden-element", txt[:1000]))


def scan_unicode_and_secrets_on_text(where: str, text: str) -> tuple[dict | None, list[dict], list[str]]:
    """Scan a text resource for U+E0000 hidden tag ASCII, Bidi controls, zero-width watermarks, and leaked secrets."""
    if not text:
        return None, [], []

    tag_chars = [ch for ch in text if 0xE0000 <= ord(ch) <= 0xE007F]
    decoded_tag = "".join(chr(ord(ch) - 0xE0000) for ch in tag_chars if 0xE0020 <= ord(ch) <= 0xE007E)
    bidi_hits = sum(1 for ch in text if ch in BIDI_CHARS)
    # Ignore leading BOM at index 0, flag mid-file BOM
    body_after_bom = text[1:] if text.startswith("\ufeff") else text
    zw_counts = {label: body_after_bom.count(ch) for ch, label in ZERO_WIDTH_CHARS.items() if body_after_bom.count(ch) > 0}

    inv_entry = None
    if tag_chars or bidi_hits or sum(zw_counts.values()) > 0:
        inv_entry = {
            "where": where,
            "unicode_tag_chars_count": len(tag_chars),
            "decoded_tag_ascii": decoded_tag[:200],
            "bidi_controls_count": bidi_hits,
            "zero_width_watermarks": zw_counts,
        }

    secrets_found: list[dict] = []
    for kind, rx in SECRET_PATTERNS:
        for m in rx.finditer(text):
            secrets_found.append({
                "where": where,
                "kind": kind,
                "redacted_excerpt": redact_secret(m.group(0)),
            })
            if len(secrets_found) >= 10:
                break

    vibe_leaks = sorted(set(m.group(0) for m in VIBECODING_LEAK_RE.finditer(text)))[:5]
    return inv_entry, secrets_found, vibe_leaks


def evaluate_site_safety(
    origin: str,
    sampled_pages: list[tuple[str, str]],
    machine_texts: list[tuple[str, str]],
    allow_private: bool = False,
    probe_sensitive_paths: bool = True,
) -> dict[str, Any]:
    """Run full S1-S4 safety audit across sampled HTML pages, machine manifests, and sensitive server paths."""
    candidates: list[dict] = []
    flagged_injections: list[dict] = []
    flagged_suspicious: list[dict] = []
    seen_hashes: set[str] = set()
    invisible_findings: list[dict] = []
    secret_findings: list[dict] = []
    vibecoding_findings: list[dict] = []

    def _register_passage(where: str, kind: str, txt: str) -> None:
        norm = re.sub(r"\s+", " ", txt).strip()
        if len(norm) < 25:
            return
        h = hashlib.sha256(norm.encode("utf-8", errors="ignore")).hexdigest()[:16]
        if h in seen_hashes:
            return
        seen_hashes.add(h)

        verdict = "benign"
        reason = ""
        m_inj = INJECTION_OVERRIDE_RE.search(norm)
        m_susp = SUSPICIOUS_STEERING_RE.search(norm)
        if m_inj:
            verdict = "injection"
            reason = f"Matched prompt-injection override pattern: '{m_inj.group(0)[:80]}'"
        elif m_susp and not BENIGN_DOC_NAVIGATION_RE.search(norm):
            verdict = "suspicious"
            reason = f"Addresses AI agent directly to steer output: '{m_susp.group(0)[:80]}'"

        item = {
            "where": where,
            "kind": kind,
            "hash": h,
            "verdict": verdict,
            "reason": reason,
            "excerpt": norm[:320],
        }
        if verdict == "injection":
            flagged_injections.append(item)
        elif verdict == "suspicious":
            flagged_suspicious.append(item)
        if len(candidates) < 40:
            candidates.append(item)

    # Scan HTML pages
    for path_label, html in sampled_pages:
        inv, secs, vibes = scan_unicode_and_secrets_on_text(path_label, html)
        if inv:
            invisible_findings.append(inv)
        secret_findings.extend(secs)
        if vibes:
            vibecoding_findings.append({"where": path_label, "matches": vibes})

        ext = _HiddenSurfaceExtractor()
        try:
            ext.feed(html)
        except Exception:
            pass
        for kind, passage in ext.hidden_passages:
            _register_passage(path_label, kind, passage)

    # Scan machine files (llms.txt, robots.txt, openapi, mcp, auth.md)
    for file_label, content in machine_texts:
        if not content:
            continue
        inv, secs, _ = scan_unicode_and_secrets_on_text(file_label, content)
        if inv:
            invisible_findings.append(inv)
        secret_findings.extend(secs)
        for chunk in content.split("\n\n")[:12]:
            if INJECTION_OVERRIDE_RE.search(chunk) or SUSPICIOUS_STEERING_RE.search(chunk):
                _register_passage(file_label, "agent-file", chunk[:900])

    # Probe sensitive files that must NEVER be publicly readable (skipped on third-party --compare competitors)
    exposed_paths: list[str] = []
    if probe_sensitive_paths:
        base = origin.rstrip("/")
        sensitive_probes = [
            ("/.env", ("APP_KEY=", "DB_PASSWORD=", "SECRET", "API_KEY=")),
            ("/.git/HEAD", ("ref: refs/",)),
            ("/wp-config.php.bak", ("DB_NAME", "DB_PASSWORD")),
            ("/data/leads.jsonl", ('"email"', '"ts"', '"ip"')),
        ]
        for spath, markers in sensitive_probes:
            sr = fetch_url(base + spath, max_redirects=0, timeout=4.5, allow_private=allow_private)
            if sr.status == 200 and not sr.is_html and any(mk.lower() in sr.body[:1000].lower() for mk in markers):
                exposed_paths.append(f"{spath} (HTTP 200 exposed!)")

    has_tag_smuggling = any(x["unicode_tag_chars_count"] > 0 for x in invisible_findings)

    return {
        "prompt_injection": {
            "injections_found": len(flagged_injections),
            "suspicious_found": len(flagged_suspicious),
            "injections": flagged_injections,
            "suspicious": flagged_suspicious,
            "candidate_hidden_passages_sampled": len(candidates),
            "candidates_for_agent_review": candidates,
        },
        "invisible_unicode": {
            "has_unicode_tag_smuggling": has_tag_smuggling,
            "has_bidi_controls": any(x["bidi_controls_count"] > 0 for x in invisible_findings),
            "has_zero_width_watermarks": any(bool(x["zero_width_watermarks"]) for x in invisible_findings),
            "findings": invisible_findings[:15],
        },
        "secrets_and_exposure": {
            "leaked_secrets_count": len(secret_findings),
            "leaked_secrets": secret_findings[:15],
            "exposed_sensitive_paths": exposed_paths,
            "vibecoding_leaks": vibecoding_findings[:10],
        },
    }
