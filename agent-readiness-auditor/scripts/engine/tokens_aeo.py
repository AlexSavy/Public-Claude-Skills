"""
Token Efficiency, HTML Structure, 5-Layer JSON-LD, Citability (AEO/RAG) & Full-Page Zipf / Anti-AI Analyzer.
Pure Python 3.10+ stdlib — 100% deterministic from target URL.
"""

from __future__ import annotations

from collections import Counter
from html.parser import HTMLParser
import json
import math
import re
import urllib.parse
from typing import Any

from .http_probe import FetchResult, fetch_url

FUNCTION_WORDS: dict[str, set[str]] = {
    "en": {"the", "and", "to", "of", "in", "a", "for", "is", "on", "that", "with", "as", "by", "at", "from", "or", "an", "are", "be", "this", "it", "not", "can", "you", "your"},
    "fr": {"de", "la", "le", "les", "et", "des", "en", "un", "une", "du", "dans", "pour", "que", "qui", "sur", "au", "aux", "par", "est", "plus", "avec", "ne", "pas", "ou", "ce"},
    "de": {"der", "die", "und", "in", "den", "von", "zu", "das", "mit", "sich", "des", "auf", "f\u00fcr", "ist", "im", "dem", "nicht", "ein", "eine", "als", "auch", "es", "an", "werden", "oder"},
    "pl": {"w", "i", "na", "z", "do", "\u017ce", "o", "nie", "to", "si\u0119", "jest", "od", "po", "jak", "za", "dla", "czy", "ale", "lub", "przez", "co", "oraz", "tym", "tego"},
    "uk": {"\u0456", "\u0432", "\u0443", "\u043d\u0430", "\u0437", "\u0442\u0430", "\u0434\u043e", "\u0449\u043e", "\u043d\u0435", "\u0437\u0430", "\u0434\u043b\u044f", "\u044f\u043a", "\u0446\u0435", "\u0432\u0456\u0434", "\u0430\u0431\u043e", "\u043f\u043e", "\u0430\u043b\u0435", "\u043f\u0440\u043e", "\u043f\u0440\u0438", "\u0456\u0437", "\u0447\u0438", "\u043c\u0438", "\u0432\u0438", "\u0454"},
    "es": {"de", "la", "que", "el", "en", "y", "a", "los", "del", "se", "las", "por", "un", "para", "con", "no", "una", "su", "al", "lo", "como", "m\u00e1s", "pero", "sus", "o"},
}

PRONOUN_OPENERS_RE = re.compile(
    r"^(?:It|This|These|Those|They|He|She|That|"
    r"\u0426\u0435|\u0426\u0435\u0439|\u0426\u044f|\u0426\u0456|\u0412\u0456\u043d|\u0412\u043e\u043d\u0430|\u0412\u043e\u043d\u043e|\u0412\u043e\u043d\u0438|"
    r"Il|Elle|Cela|Ce|Cette|Ces|Ils|"
    r"Es|Dies|Diese|Dieser|Sie|"
    r"To|Ten|Ta|Te)\b",
    re.I,
)

GENERIC_VAGUE_RE = re.compile(
    r"\b(?:many platforms|leading providers|various options|studies show|experts agree|"
    r"numerous companies|industry leaders|in today's digital world|in today's fast-paced|"
    r"\u0431\u0430\u0433\u0430\u0442\u043e \u043f\u043b\u0430\u0442\u0444\u043e\u0440\u043c|\u043f\u0440\u043e\u0432\u0456\u0434\u043d\u0456 \u043a\u043e\u043c\u043f\u0430\u043d\u0456\u0457|\u0443 \u0441\u0443\u0447\u0430\u0441\u043d\u043e\u043c\u0443 \u0441\u0432\u0456\u0442\u0456|\u0434\u043e\u0441\u043b\u0456\u0434\u0436\u0435\u043d\u043d\u044f \u043f\u043e\u043a\u0430\u0437\u0443\u044e\u0442\u044c|"
    r"de nombreuses plateformes|dans le monde moderne|viele plattformen|heutzutage)\b",
    re.I,
)

WEAK_ANCHORS = {
    "click here", "read more", "learn more", "more", "here", "link", "visit", "details", "see more",
    "\u0442\u0443\u0442", "\u0447\u0438\u0442\u0430\u0442\u0438 \u0434\u0430\u043b\u0456", "\u0434\u0435\u0442\u0430\u043b\u044c\u043d\u0456\u0448\u0435", "\u043f\u043e\u0441\u0438\u043b\u0430\u043d\u043d\u044f", "cliquez ici", "en savoir plus", "hier klicken", "mehr erfahren",
}

AI_MEDIA_FOOTPRINT_RE = re.compile(
    r"(?:pravatar\.cc|picsum\.photos|placehold\.co|randomuser\.me|"
    r"ChatGPT_Image|DALL[-_]E|ComfyUI_|Midjourney|flux_dev|flux_schnell)",
    re.I,
)

PLACEHOLDER_TEXT_RE = re.compile(
    r"\b(?:lorem ipsum|todo:|fixme:|\[insert\b|\{\{[^}]{1,40}\}\})",
    re.I,
)

SPA_MOUNT_IDS = {"root", "app", "__next", "__nuxt", "svelte"}


def estimate_tokens(text: str) -> int:
    """Language-aware token estimate (accounts for UTF-8 multi-byte BPE expansion)."""
    if not text:
        return 0
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    non_ascii = len(text) - ascii_chars
    return max(1, int(round(ascii_chars / 4.0 + non_ascii / 2.1)))


class _PageDOMInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, dict[str, str]]] = []
        self.element_ids: set[str] = set()
        self.head_count = 0
        self.title = ""
        self._in_title = False
        self.html_lang = ""
        self.metas: list[dict[str, str]] = []
        self.links_head: list[dict[str, str]] = []
        self.json_ld_raw: list[str] = []
        self._in_json_ld = False
        self._cur_script_buf: list[str] = []
        self._in_script = False
        self._in_style = False
        self._in_svg = False
        self._cur_svg_has_label = False
        self.informative_svgs_unlabelled = 0
        self.script_chars = 0
        self.style_svg_chars = 0

        self.headings: list[tuple[int, str, int]] = []
        self._cur_heading_lvl: int | None = None
        self._cur_heading_buf: list[str] = []

        self.landmarks = {"main": 0, "article": 0, "nav": 0, "header": 0, "footer": 0}
        self.main_text_parts: list[str] = []
        self.boilerplate_text_parts: list[str] = []
        self.all_visible_parts: list[str] = []
        self.first_main_raw_offset: int | None = None
        self._raw_char_cursor = 0
        self.opacity_zero_blocks = 0

        self.anchors: list[dict[str, str]] = []
        self._cur_a_attrs: dict[str, str] | None = None
        self._cur_a_buf: list[str] = []
        self._cur_a_in_main = False
        self._cur_a_in_ugc = False

        self.images: list[dict[str, str]] = []
        self.videos_count = 0
        self.video_tracks_vtt: list[str] = []
        self.canvases_count = 0
        self.iframes: list[dict[str, str]] = []
        self.tables: list[dict[str, Any]] = []
        self._cur_table: dict[str, Any] | None = None
        self._cur_table_buf: list[str] = []

        self.forms_count = 0
        self.password_inputs = 0
        self.prechecked_boxes = 0
        self.webmcp_forms: list[dict[str, str]] = []
        self.spa_mounts: list[str] = []
        self.nosnippet_blocks = 0
        self.li_count = 0
        self.li_bold_colon_count = 0
        self._in_li = False
        self._cur_li_html: list[str] = []
        self.paragraphs: list[str] = []
        self.para_strong_counts: list[int] = []
        self._in_p = False
        self._cur_p_buf: list[str] = []
        self._cur_p_strongs = 0

    def _inside_hidden(self) -> bool:
        for _, attrs in self.stack:
            if "hidden" in attrs or attrs.get("aria-hidden") == "true":
                return True
            st = attrs.get("style", "").lower().replace(" ", "")
            if "display:none" in st or "visibility:hidden" in st:
                return True
        return False

    def _inside_main(self) -> bool:
        for tag, attrs in self.stack:
            if tag in ("main", "article") or attrs.get("role") == "main":
                return True
        return False

    def _inside_chrome(self) -> bool:
        for tag, attrs in self.stack:
            if tag in ("nav", "header", "footer", "aside") or attrs.get("role") in ("navigation", "banner", "contentinfo"):
                return True
        return False

    def _inside_ugc(self) -> bool:
        for _, attrs in self.stack:
            cid = (attrs.get("id", "") + " " + attrs.get("class", "")).lower()
            if any(tok in cid for tok in ("comment-content", "comment-body", "ugc-", "wpdiscuz", "disqus")):
                return True
        return False

    def handle_starttag(self, tag: str, attrs_list: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attrs = {(k or "").lower(): (v if v is not None else "") for k, v in attrs_list}
        self.stack.append((t, attrs))

        if attrs.get("id"):
            self.element_ids.add(attrs["id"].strip())
        if t == "a" and attrs.get("name"):
            self.element_ids.add(attrs["name"].strip())

        if "data-nosnippet" in attrs:
            self.nosnippet_blocks += 1

        st_norm = attrs.get("style", "").lower().replace(" ", "")
        if ("opacity:0;" in st_norm or st_norm.endswith("opacity:0")) and attrs.get("aria-hidden") != "true":
            self.opacity_zero_blocks += 1

        if t == "html" and not self.html_lang:
            self.html_lang = attrs.get("lang", "").strip()
        elif t == "head":
            self.head_count += 1
        elif t == "title":
            if not self._in_svg:
                self._in_title = True
            else:
                self._cur_svg_has_label = True
        elif t == "meta":
            self.metas.append(attrs)
        elif t == "link":
            self.links_head.append(attrs)
        elif t == "script":
            self._in_script = True
            self._cur_script_buf = []
            if "ld+json" in attrs.get("type", "").lower():
                self._in_json_ld = True
        elif t == "style":
            self._in_style = True
        elif t == "svg":
            self._in_svg = True
            self._cur_svg_has_label = bool(attrs.get("aria-label") or attrs.get("aria-labelledby") or attrs.get("aria-hidden") == "true")
            if attrs.get("role") == "img" and not self._cur_svg_has_label:
                pass
        elif t in ("main", "article", "nav", "header", "footer"):
            if not self._inside_hidden():
                self.landmarks[t] += 1
        if attrs.get("role") == "main" and t != "main" and not self._inside_hidden():
            self.landmarks["main"] += 1

        if t == "div" and attrs.get("id") in SPA_MOUNT_IDS:
            self.spa_mounts.append(attrs["id"])

        if t in ("h1", "h2", "h3", "h4", "h5", "h6") and not self._inside_hidden():
            self._cur_heading_lvl = int(t[1])
            self._cur_heading_buf = []
        elif t == "a":
            self._cur_a_attrs = attrs
            self._cur_a_buf = []
            self._cur_a_in_main = self._inside_main() and not self._inside_chrome()
            self._cur_a_in_ugc = self._inside_ugc()
        elif t == "img":
            self.images.append(attrs)
            if self._cur_a_attrs is not None and attrs.get("alt"):
                self._cur_a_buf.append(attrs["alt"])
        elif t == "video":
            self.videos_count += 1
        elif t == "track" and attrs.get("kind") in ("captions", "subtitles", "") and attrs.get("src"):
            self.video_tracks_vtt.append(attrs["src"])
        elif t == "canvas":
            self.canvases_count += 1
        elif t == "iframe":
            self.iframes.append(attrs)
        elif t == "table":
            pos = len(" ".join(self.all_visible_parts))
            self._cur_table = {"th": 0, "tr": 0, "char_pos": pos, "sample": ""}
            self._cur_table_buf = []
        elif t == "th" and self._cur_table is not None:
            self._cur_table["th"] += 1
        elif t == "tr" and self._cur_table is not None:
            self._cur_table["tr"] += 1
        elif t == "form":
            self.forms_count += 1
            if "toolname" in attrs or "tooldescription" in attrs:
                self.webmcp_forms.append({
                    "toolname": attrs.get("toolname", ""),
                    "tooldescription": attrs.get("tooldescription", ""),
                    "action": attrs.get("action", ""),
                })
        elif t == "input":
            itype = attrs.get("type", "text").lower()
            if itype == "password":
                self.password_inputs += 1
            if itype == "checkbox" and "checked" in attrs:
                self.prechecked_boxes += 1
        elif t == "li":
            self._in_li = True
            self._cur_li_html = []
        elif t == "p":
            self._in_p = True
            self._cur_p_buf = []
            self._cur_p_strongs = 0
        elif t in ("strong", "b"):
            if self._in_p:
                self._cur_p_strongs += 1
            if self._in_li:
                self._cur_li_html.append("<strong>")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title" and not self._in_svg:
            self._in_title = False
        elif t == "script":
            raw_s = "".join(self._cur_script_buf)
            self.script_chars += len(raw_s)
            if self._in_json_ld:
                self.json_ld_raw.append(raw_s.strip())
            self._in_script = False
            self._in_json_ld = False
        elif t == "style":
            self._in_style = False
        elif t == "svg":
            for st_tag, st_attrs in reversed(self.stack):
                if st_tag == "svg":
                    if st_attrs.get("role") == "img" and not self._cur_svg_has_label:
                        self.informative_svgs_unlabelled += 1
                    break
            self._in_svg = False
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6") and self._cur_heading_lvl == int(t[1]):
            htxt = re.sub(r"\s+", " ", "".join(self._cur_heading_buf)).strip()
            self.headings.append((self._cur_heading_lvl, htxt, len(" ".join(self.all_visible_parts))))
            self._cur_heading_lvl = None
        elif t == "a" and self._cur_a_attrs is not None:
            atxt = re.sub(r"\s+", " ", "".join(self._cur_a_buf)).strip()
            if not atxt:
                atxt = self._cur_a_attrs.get("aria-label", "").strip()
            self.anchors.append({
                **self._cur_a_attrs,
                "text": atxt,
                "_in_main": "1" if self._cur_a_in_main else "",
                "_in_ugc": "1" if self._cur_a_in_ugc else "",
            })
            self._cur_a_attrs = None
        elif t == "table" and self._cur_table is not None:
            self._cur_table["sample"] = re.sub(r"\s+", " ", "".join(self._cur_table_buf)).strip()[:300]
            self.tables.append(self._cur_table)
            self._cur_table = None
        elif t == "li" and self._in_li:
            self._in_li = False
            self.li_count += 1
            li_s = "".join(self._cur_li_html).strip()
            if re.match(r"^<strong>[^<]{2,60}?[:\u2014\u2013-]\s*</strong>|^<strong>[^<]{2,60}?</strong>\s*[:\u2014\u2013-]", li_s):
                self.li_bold_colon_count += 1
        elif t == "p" and self._in_p:
            self._in_p = False
            ptxt = re.sub(r"\s+", " ", "".join(self._cur_p_buf)).strip()
            if len(ptxt.split()) >= 12:
                self.paragraphs.append(ptxt)
                self.para_strong_counts.append(self._cur_p_strongs)
        elif t in ("strong", "b") and self._in_li:
            self._cur_li_html.append("</strong>")

        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == t:
                del self.stack[i:]
                break

    def handle_data(self, data: str) -> None:
        self._raw_char_cursor += len(data)
        if self._in_title:
            self.title += data
            return
        if self._in_script:
            self._cur_script_buf.append(data)
            return
        if self._in_style or self._in_svg:
            self.style_svg_chars += len(data)
            return
        if self._inside_hidden():
            return

        cleaned = data.strip()
        if not cleaned:
            return

        if self._cur_heading_lvl is not None:
            self._cur_heading_buf.append(data)
        if self._cur_a_attrs is not None:
            self._cur_a_buf.append(data)
        if self._cur_table is not None:
            self._cur_table_buf.append(data)
        if self._in_li:
            self._cur_li_html.append(data)
        if self._in_p:
            self._cur_p_buf.append(data)

        self.all_visible_parts.append(cleaned)
        if self._inside_main() and not self._inside_chrome():
            if self.first_main_raw_offset is None:
                self.first_main_raw_offset = self._raw_char_cursor
            self.main_text_parts.append(cleaned)
        elif not self._inside_chrome() and self.landmarks["main"] == 0 and self.landmarks["article"] == 0:
            self.main_text_parts.append(cleaned)
        else:
            self.boilerplate_text_parts.append(cleaned)


def analyze_page(res: FetchResult, origin: str, check_external_links: bool = False, allow_private: bool = False) -> dict:
    """Run complete deterministic Readability, Token Cost, Metadata, JSON-LD, AEO & Zipf/Anti-AI analysis on one page."""
    html = res.body or ""
    p = _PageDOMInspector()
    try:
        p.feed(html)
    except Exception:
        pass

    full_visible_text = " ".join(p.all_visible_parts)
    main_text = " ".join(p.main_text_parts) if p.main_text_parts else full_visible_text
    boilerplate_text = " ".join(p.boilerplate_text_parts)
    is_home = urllib.parse.urlparse(res.final_url).path in ("", "/")

    m_main_pos = re.search(r"<(?:main|article)\b|role\s*=\s*[\"']main[\"']", html, re.I)
    starts_at_raw_char = m_main_pos.start() if m_main_pos else (len(html) // 5 if main_text else len(html))
    starts_at_token = estimate_tokens(html[:starts_at_raw_char])

    raw_tokens = estimate_tokens(html)
    main_tokens = estimate_tokens(main_text)
    boiler_tokens = estimate_tokens(boilerplate_text)
    script_tokens = estimate_tokens("x" * p.script_chars)
    style_tokens = estimate_tokens("x" * p.style_svg_chars)
    markup_tokens = max(0, raw_tokens - (main_tokens + boiler_tokens + script_tokens + style_tokens))
    content_share_pct = round((main_tokens / max(1, raw_tokens)) * 100.0, 1)
    est_md_tokens = int(round(main_tokens * 1.12))
    md_saving_pct = round(max(0.0, (1.0 - est_md_tokens / max(1, raw_tokens)) * 100.0), 1)

    robots_directives: list[str] = []
    bing_ai_grounding = ""
    meta_desc = ""
    is_agentic_type = ""
    og: dict[str, str] = {}
    twitter_card = ""
    has_meta_refresh = False
    blocks_zoom = False

    if "x-robots-tag" in res.headers:
        robots_directives.append(res.headers["x-robots-tag"].lower())

    for m in p.metas:
        name = m.get("name", "").lower()
        prop = m.get("property", "").lower()
        http_eq = m.get("http-equiv", "").lower()
        content = m.get("content", "").strip()
        if http_eq == "refresh" and content:
            has_meta_refresh = True
        if name == "viewport":
            clow = content.lower().replace(" ", "")
            if "user-scalable=no" in clow or "user-scalable=0" in clow or re.search(r"maximum-scale=1(?:\.0)?(?:[,;]|$)", clow):
                blocks_zoom = True
        if name in ("robots", "googlebot", "bingbot"):
            robots_directives.append(content.lower())
            if "ai-grounding:" in content.lower():
                bing_ai_grounding = content.lower()
        elif name == "description" and not meta_desc:
            meta_desc = content
        elif name == "is-agentic-site-type":
            is_agentic_type = content.lower()
        elif name == "twitter:card":
            twitter_card = content
        if prop.startswith("og:"):
            og[prop] = content

    robots_joined = " , ".join(robots_directives)
    has_noindex = bool(re.search(r"\b(?:noindex|none)\b", robots_joined))
    has_nosnippet = bool(re.search(r"\bnosnippet\b|max-snippet\s*:\s*0\b", robots_joined)) or p.nosnippet_blocks > 0
    has_max_snippet_opt_in = "max-snippet:-1" in robots_joined.replace(" ", "")
    has_max_image_large = "max-image-preview:large" in robots_joined.replace(" ", "")
    has_noarchive = bool(re.search(r"\b(?:noarchive|nocache)\b", robots_joined))

    canonicals = [l.get("href", "").strip() for l in p.links_head if "canonical" in l.get("rel", "").lower().split()]
    hreflangs = [(l.get("hreflang", "").strip().lower(), l.get("href", "").strip()) for l in p.links_head if "alternate" in l.get("rel", "").lower() and l.get("hreflang")]
    has_x_default = any(hl == "x-default" for hl, _ in hreflangs)
    hreflang_broken: list[str] = []
    if is_home and hreflangs:
        for hl_code, hl_url in hreflangs[:4]:
            if not hl_url.startswith("http"):
                hreflang_broken.append(f"{hl_code}: relative URL '{hl_url}'")
            else:
                hr = fetch_url(hl_url, max_redirects=2, timeout=4.5, allow_private=allow_private)
                if hr.status is None or hr.status >= 400:
                    hreflang_broken.append(f"{hl_code}: {hl_url} -> HTTP {hr.status}")

    # Verify og:image live status on homepage
    og_img_url = og.get("og:image", "").strip()
    og_img_ok = False
    if og_img_url.startswith("https://"):
        if is_home:
            ogr = fetch_url(og_img_url, max_redirects=2, timeout=4.5, allow_private=allow_private)
            og_img_ok = bool(ogr.status == 200)
        else:
            og_img_ok = True

    describedby_links = [l.get("href", "") for l in p.links_head if "describedby" in l.get("rel", "").lower()]
    md_alternates = [l.get("href", "") for l in p.links_head if "alternate" in l.get("rel", "").lower() and "markdown" in l.get("type", "").lower()]

    json_ld_report = _analyze_json_ld(
        p.json_ld_raw,
        full_visible_text,
        canonicals[0] if canonicals else res.final_url,
        allow_private=allow_private,
        verify_same_as=is_home,
    )

    h1s = [txt for lvl, txt, _ in p.headings if lvl == 1]
    empty_headings = sum(1 for _, txt, _ in p.headings if not txt)
    skipped_levels = 0
    prev_lvl = 0
    for lvl, _, _ in p.headings:
        if prev_lvl and lvl > prev_lvl + 1:
            skipped_levels += 1
        prev_lvl = lvl

    origin_host = urllib.parse.urlparse(origin).netloc.lower().lstrip("www.")
    weak_anchor_hits: list[str] = []
    dead_hrefs: list[str] = []
    broken_inpage_anchors: list[str] = []
    escaped_quote_hrefs: list[str] = []
    go_links_total = 0
    go_links_missing_sponsored = 0
    internal_links_count = 0
    main_internal_links_count = 0
    ugc_links_total = 0
    ugc_unmarked_links = 0
    dataset_urls: list[str] = []
    external_citation_urls: list[str] = []
    google_pref_source_present = False
    google_pref_source_issues: list[str] = []

    for a in p.anchors:
        href = a.get("href", "").strip()
        txt = a.get("text", "").strip()
        rel = a.get("rel", "").lower()
        if not href or href == "#" or href.lower().startswith("javascript:"):
            dead_hrefs.append(txt[:40] or href or "<empty>")
            continue
        if href.startswith("#") and len(href) > 1:
            frag = urllib.parse.unquote(href[1:])
            if frag and frag not in p.element_ids and frag.lower() != "top":
                broken_inpage_anchors.append(f"#{frag}")
            continue
        if "%22" in href or '"' in href:
            escaped_quote_hrefs.append(href[:80])
        if txt.lower() in WEAK_ANCHORS:
            weak_anchor_hits.append(f"'{txt}' -> {href[:60]}")

        full_h = urllib.parse.urljoin(res.final_url, href)
        ph = urllib.parse.urlparse(full_h)
        h_host = ph.netloc.lower().lstrip("www.")

        if a.get("_in_ugc"):
            ugc_links_total += 1
            if "ugc" not in rel and "nofollow" not in rel:
                ugc_unmarked_links += 1

        if ph.path.lower().endswith((".csv", ".tsv")) or ("/data/" in ph.path.lower() and ph.path.lower().endswith(".json")):
            if full_h not in dataset_urls:
                dataset_urls.append(full_h)

        if any(seg in ph.path.lower() for seg in ("/out/", "/redirect/", "/track/", "/refer/", "/go/")):
            go_links_total += 1
            if "sponsored" not in rel and "nofollow" not in rel:
                go_links_missing_sponsored += 1
        elif h_host == origin_host:
            internal_links_count += 1
            if a.get("_in_main"):
                main_internal_links_count += 1
        elif ph.scheme in ("http", "https"):
            if "google.com/preferences/" in full_h:
                google_pref_source_present = True
                if "/preferences/favorites" in full_h:
                    google_pref_source_issues.append("Uses legacy /preferences/favorites?q= instead of /preferences/source?q=")
                q_m = re.search(r"[?&]q=([^&]+)", full_h)
                if q_m and "/" in urllib.parse.unquote(q_m.group(1)).strip("/"):
                    google_pref_source_issues.append(f"Google Preferred Sources ?q= passes subfolder '{q_m.group(1)}' instead of bare domain")
            elif not any(s in h_host for s in ("twitter.com", "x.com", "facebook.com", "linkedin.com", "instagram.com", "youtube.com", "t.me")):
                if full_h not in external_citation_urls:
                    external_citation_urls.append(full_h)

    if "publication-id-free" in html:
        google_pref_source_present = True
        google_pref_source_issues.append("SwG publisher.js loaded with dummy 'publication-id-free' placeholder")

    # Verify VTT tracks & linked CSV/JSON datasets on homepage
    vtt_full_urls = [urllib.parse.urljoin(res.final_url, v) for v in p.video_tracks_vtt]
    broken_datasets_or_vtt: list[str] = []
    if is_home and (vtt_full_urls or dataset_urls):
        for du in (vtt_full_urls + dataset_urls)[:4]:
            dr = fetch_url(du, max_redirects=2, timeout=4.5, allow_private=allow_private)
            if dr.status != 200 or dr.is_html:
                broken_datasets_or_vtt.append(f"{du} (HTTP {dr.status}, html={dr.is_html})")

    broken_external_citations: list[str] = []
    if check_external_links:
        for ext_u in external_citation_urls[:6]:
            er = fetch_url(ext_u, max_redirects=3, timeout=5.0, allow_private=allow_private)
            if er.status in (404, 410) or (er.error and "SSRF" not in er.error and "DNS" in er.error):
                broken_external_citations.append(f"{ext_u} ({er.status or er.error})")

    ai_media_hits: list[str] = []
    for img in p.images:
        src = img.get("src", "")
        m_ai = AI_MEDIA_FOOTPRINT_RE.search(src)
        if m_ai:
            ai_media_hits.append(src[:90])

    aeo = _analyze_aeo_and_zipf(
        html=html,
        full_visible_text=full_visible_text,
        main_text=main_text,
        html_lang=p.html_lang,
        headings=p.headings,
        tables=p.tables,
        paragraphs=p.paragraphs,
        para_strong_counts=p.para_strong_counts,
        li_count=p.li_count,
        li_bold_colon_count=p.li_bold_colon_count,
    )

    words_count = len(main_text.split())
    is_soft_404 = (
        res.status == 200
        and (
            words_count < 80
            or bool(re.search(r"\b(?:page not found|404 error|404 not found)\b", (p.title + " " + " ".join(h1s)).lower()))
        )
    )
    empty_spa_shell = bool(p.spa_mounts and len(main_text) < 500) or (
        len(main_text) < 350 and bool(re.search(r"enable javascript|need to enable javascript", html, re.I))
    )

    has_visible_date = bool(
        re.search(r"<time\b|(?:updated|published|verified|checked|\u043e\u043d\u043e\u0432\u043b\u0435\u043d\u043e|\u043f\u0435\u0440\u0435\u0432\u0456\u0440\u0435\u043d\u043e|mis \u00e0 jour|aktualisiert)\s*:?\s*\d", html, re.I)
    )

    title_clean = re.sub(r"\s+", " ", p.title).strip()
    title_dup_brand = False
    t_parts = [seg.strip().lower() for seg in re.split(r"\s*[|\u2014\u2013-]\s*", title_clean) if len(seg.strip()) >= 3]
    if len(t_parts) >= 2 and len(set(t_parts)) < len(t_parts):
        title_dup_brand = True

    desc_has_placeholder = bool(PLACEHOLDER_TEXT_RE.search(meta_desc))

    # Lang vs stopwords sanity check
    lang_code = p.html_lang.split("-")[0].lower() if p.html_lang else ""
    lang_valid_bcp47 = bool(re.match(r"^[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*$", p.html_lang))
    lang_matches_text = True
    if lang_code in FUNCTION_WORDS and words_count >= 80:
        sample_words = re.findall(r"[a-zA-Z\u0400-\u04ff\u00c0-\u017f]{2,}", main_text.lower())
        expected_hits = sum(1 for w in sample_words if w in FUNCTION_WORDS[lang_code])
        if len(sample_words) >= 80 and (expected_hits / len(sample_words)) < 0.04:
            lang_matches_text = False

    sec_headers = {
        "hsts": bool(res.headers.get("strict-transport-security")),
        "nosniff": "nosniff" in res.headers.get("x-content-type-options", "").lower(),
        "referrer_policy": bool(res.headers.get("referrer-policy")),
    }

    return {
        "url": res.final_url,
        "status": res.status,
        "redirect_hops": len(res.redirects),
        "ttfb_ms": res.ttfb_ms,
        "raw_bytes": res.raw_bytes_len,
        "compression": res.content_encoding or "none",
        "cache_control": res.headers.get("cache-control", ""),
        "etag_or_lastmod": bool(res.headers.get("etag") or res.headers.get("last-modified")),
        "security_headers": sec_headers,
        "head_count": p.head_count,
        "title": title_clean,
        "title_duplicated_segment": title_dup_brand,
        "meta_description": meta_desc,
        "meta_description_placeholder": desc_has_placeholder,
        "html_lang": p.html_lang,
        "html_lang_valid_bcp47": lang_valid_bcp47,
        "html_lang_matches_text": lang_matches_text,
        "has_meta_refresh": has_meta_refresh,
        "blocks_zoom": blocks_zoom,
        "is_agentic_site_type": is_agentic_type,
        "canonicals": canonicals,
        "hreflang_count": len(hreflangs),
        "hreflang_has_x_default": has_x_default,
        "hreflang_broken": hreflang_broken,
        "describedby_links": describedby_links,
        "markdown_alternate_links": md_alternates,
        "noindex": has_noindex,
        "nosnippet": has_nosnippet,
        "max_snippet_minus_1": has_max_snippet_opt_in,
        "max_image_preview_large": has_max_image_large,
        "noarchive_or_nocache": has_noarchive,
        "bing_ai_grounding": bing_ai_grounding,
        "open_graph": {
            "has_title": bool(og.get("og:title")),
            "has_description": bool(og.get("og:description")),
            "has_url": bool(og.get("og:url")),
            "has_image": bool(og_img_url.startswith("https://")),
            "image_live_ok": og_img_ok,
            "image_url": og_img_url,
            "twitter_card": twitter_card,
        },
        "content_delivery": {
            "word_count": words_count,
            "char_count": len(main_text),
            "empty_spa_shell": empty_spa_shell,
            "spa_mounts": p.spa_mounts,
            "opacity_zero_blocks": p.opacity_zero_blocks,
            "is_soft_404": is_soft_404,
            "canvases": p.canvases_count,
            "iframes": len(p.iframes),
            "videos": p.videos_count,
            "video_vtt_tracks": len(p.video_tracks_vtt),
            "dataset_links": len(dataset_urls),
            "broken_datasets_or_vtt": broken_datasets_or_vtt,
        },
        "tokens": {
            "raw_tokens": raw_tokens,
            "main_tokens": main_tokens,
            "content_share_pct": content_share_pct,
            "starts_at_token": starts_at_token,
            "estimated_markdown_tokens": est_md_tokens,
            "markdown_saving_pct": md_saving_pct,
            "parts": {
                "main": main_tokens,
                "boilerplate": boiler_tokens,
                "markup": markup_tokens,
                "scripts": script_tokens,
                "styles_and_svg": style_tokens,
            },
        },
        "structure": {
            "landmarks": p.landmarks,
            "h1_count": len(h1s),
            "h1_texts": h1s[:3],
            "heading_count": len(p.headings),
            "skipped_heading_levels": skipped_levels,
            "empty_headings": empty_headings,
            "images_total": len(p.images),
            "images_missing_alt": sum(1 for img in p.images if "alt" not in img and img.get("aria-hidden") != "true"),
            "images_missing_dimensions": sum(1 for img in p.images if not (img.get("width") and img.get("height"))),
            "informative_svgs_unlabelled": p.informative_svgs_unlabelled,
            "ai_media_footprints": ai_media_hits[:8],
            "tables_total": len(p.tables),
            "tables_with_th": sum(1 for tb in p.tables if tb["th"] > 0),
            "has_visible_date": has_visible_date,
        },
        "links_and_forms": {
            "internal_links": internal_links_count,
            "main_internal_links": main_internal_links_count,
            "broken_inpage_anchors": broken_inpage_anchors[:8],
            "external_citation_links": len(external_citation_urls),
            "broken_external_citations": broken_external_citations,
            "weak_anchors": weak_anchor_hits[:10],
            "dead_hrefs": dead_hrefs[:10],
            "escaped_quote_hrefs": escaped_quote_hrefs[:5],
            "go_links_total": go_links_total,
            "go_links_missing_sponsored": go_links_missing_sponsored,
            "ugc_links_total": ugc_links_total,
            "ugc_unmarked_links": ugc_unmarked_links,
            "google_preferred_source_present": google_pref_source_present,
            "google_preferred_source_issues": google_pref_source_issues,
            "forms_count": p.forms_count,
            "password_inputs": p.password_inputs,
            "prechecked_checkboxes": p.prechecked_boxes,
            "declarative_webmcp_forms": p.webmcp_forms,
        },
        "json_ld": json_ld_report,
        "aeo_and_organicity": aeo,
    }


def _analyze_json_ld(raw_blocks: list[str], visible_text: str, page_url: str, allow_private: bool = False, verify_same_as: bool = False) -> dict:
    if not raw_blocks:
        return {
            "present": False,
            "valid_all": False,
            "block_count": 0,
            "double_escaped": False,
            "types": [],
            "has_organization_or_website": False,
            "org_id": "",
            "has_logo": False,
            "same_as": [],
            "same_as_live_ok": 0,
            "same_as_broken": [],
            "has_potential_action": False,
            "action_url_templates": [],
            "date_published": "",
            "date_modified": "",
            "faq_questions": 0,
            "faq_matches_visible": True,
            "unverified_aggregate_rating": False,
            "breadcrumb_on_home": False,
            "has_product_offer": False,
            "offer_has_price_and_currency": False,
            "errors": ["No application/ld+json blocks found"],
        }

    errors: list[str] = []
    double_escaped = False
    types: list[str] = []
    has_org_or_ws = False
    org_id = ""
    has_logo = False
    same_as: list[str] = []
    has_action = False
    action_templates: list[str] = []
    date_pub = ""
    date_mod = ""
    faq_qs: list[str] = []
    rating_values: list[str] = []
    has_product_offer = False
    offer_complete = False
    is_home_url = urllib.parse.urlparse(page_url).path in ("", "/")
    breadcrumb_on_home = False

    def _walk(node: Any) -> None:
        nonlocal has_org_or_ws, org_id, has_logo, has_action, date_pub, date_mod, has_product_offer, offer_complete, breadcrumb_on_home
        if isinstance(node, list):
            for x in node:
                _walk(x)
            return
        if not isinstance(node, dict):
            return
        t = node.get("@type")
        t_list = t if isinstance(t, list) else ([t] if isinstance(t, str) else [])
        for tv in t_list:
            if tv not in types:
                types.append(tv)
            if tv in ("Organization", "Corporation", "NewsMediaOrganization", "OnlineBusiness", "LocalBusiness", "WebSite"):
                if node.get("name") and node.get("url"):
                    has_org_or_ws = True
                if node.get("logo"):
                    has_logo = True
                if tv != "WebSite" and node.get("@id") and not org_id:
                    org_id = str(node["@id"])
            if tv in ("Product", "SoftwareApplication") and node.get("offers"):
                has_product_offer = True
                off = node["offers"]
                off_d = off[0] if (isinstance(off, list) and off) else (off if isinstance(off, dict) else {})
                if isinstance(off_d, dict) and off_d.get("price") is not None and off_d.get("priceCurrency"):
                    offer_complete = True
            if tv == "AggregateRating" and node.get("ratingValue") is not None:
                rating_values.append(str(node["ratingValue"]))
            if tv == "Question" and node.get("name"):
                faq_qs.append(str(node["name"]).strip())

        if node.get("sameAs"):
            sa = node["sameAs"]
            for u in (sa if isinstance(sa, list) else [sa]):
                if isinstance(u, str) and u.startswith("http") and u not in same_as:
                    same_as.append(u)
        if node.get("potentialAction"):
            has_action = True
            pa = node["potentialAction"]
            for act in (pa if isinstance(pa, list) else [pa]):
                if isinstance(act, dict):
                    tgt = act.get("target")
                    tpl = tgt.get("urlTemplate") if isinstance(tgt, dict) else (tgt if isinstance(tgt, str) else "")
                    if isinstance(tpl, str) and tpl.startswith("http"):
                        action_templates.append(tpl)
        if node.get("datePublished") and not date_pub:
            date_pub = str(node["datePublished"])
        if node.get("dateModified") and not date_mod:
            date_mod = str(node["dateModified"])

        if "BreadcrumbList" in t_list:
            if is_home_url:
                breadcrumb_on_home = True
            if isinstance(node.get("itemListElement"), list):
                page_slash = page_url.split("?")[0].endswith("/")
                for el in node["itemListElement"]:
                    if isinstance(el, dict):
                        it = el.get("item")
                        it_u = it.get("@id") if isinstance(it, dict) else (it if isinstance(it, str) else "")
                        if it_u and it_u.startswith("http"):
                            it_path = urllib.parse.urlparse(it_u).path
                            if it_path not in ("", "/") and (it_path.endswith("/") != page_slash):
                                errors.append(f"Breadcrumb item '{it_u}' trailing-slash disagrees with canonical '{page_url}'.")
                                break

        for v in node.values():
            if isinstance(v, (dict, list)):
                _walk(v)

    for idx, blk in enumerate(raw_blocks, 1):
        if re.search(r'":\s*"\{\\"|&quot;@context&quot;', blk):
            double_escaped = True
            errors.append(f"Block #{idx}: Template double-escaped JSON string or HTML entity corruption detected.")
        try:
            obj = json.loads(blk)
            if isinstance(obj, str):
                double_escaped = True
                errors.append(f"Block #{idx}: JSON-LD block double-serialized as a string instead of a JSON object.")
                continue
            if "schema.org" not in json.dumps(obj)[:400]:
                errors.append(f"Block #{idx}: Missing schema.org @context.")
            _walk(obj)
        except Exception as exc:
            errors.append(f"Block #{idx}: JSON syntax error: {exc}")

    vis_norm = re.sub(r"\s+", " ", visible_text).lower()
    faq_matches = True
    for q in faq_qs[:6]:
        q_short = re.sub(r"\s+", " ", q).strip().lower()[:45]
        if q_short and q_short not in vis_norm:
            faq_matches = False
            errors.append(f"FAQPage schema question '{q[:60]}' is not visible in page text.")
            break

    unverified_rating = False
    for rv in rating_values[:3]:
        if rv not in vis_norm:
            unverified_rating = True
            errors.append(f"AggregateRating '{rv}' in JSON-LD does not appear in visible page text.")
            break

    same_as_ok = 0
    same_as_broken: list[str] = []
    if verify_same_as and same_as:
        for su in same_as[:6]:
            if "web.archive.org" in su:
                same_as_broken.append(f"{su} (Wayback archive link should not be in sameAs)")
                continue
            sr = fetch_url(su, max_redirects=3, timeout=5.0, allow_private=allow_private)
            if sr.status is not None and sr.status < 400:
                same_as_ok += 1
            else:
                same_as_broken.append(f"{su} (HTTP {sr.status})")

    return {
        "present": True,
        "valid_all": not any("syntax error" in e or "double-escaped" in e or "double-serialized" in e for e in errors),
        "block_count": len(raw_blocks),
        "double_escaped": double_escaped,
        "types": types,
        "has_organization_or_website": has_org_or_ws,
        "org_id": org_id,
        "has_logo": has_logo,
        "same_as": same_as,
        "same_as_live_ok": same_as_ok,
        "same_as_broken": same_as_broken,
        "has_potential_action": has_action,
        "action_url_templates": action_templates[:3],
        "date_published": date_pub,
        "date_modified": date_mod,
        "faq_questions": len(faq_qs),
        "faq_matches_visible": faq_matches,
        "unverified_aggregate_rating": unverified_rating,
        "breadcrumb_on_home": breadcrumb_on_home,
        "has_product_offer": has_product_offer,
        "offer_has_price_and_currency": offer_complete,
        "errors": errors,
    }


def _analyze_aeo_and_zipf(
    *,
    html: str,
    full_visible_text: str,
    main_text: str,
    html_lang: str,
    headings: list[tuple[int, str, int]],
    tables: list[dict[str, Any]],
    paragraphs: list[str],
    para_strong_counts: list[int],
    li_count: int,
    li_bold_colon_count: int,
) -> dict:
    total_vis_chars = max(1, len(full_visible_text))
    first_table_pct = round((tables[0]["char_pos"] / total_vis_chars) * 100.0, 1) if tables else None
    has_early_table = first_table_pct is not None and first_table_pct <= 18.0
    has_answer_block = has_early_table or bool(
        re.search(r"key takeaways|tl;dr|quick verdict|at a glance|en bref|points cl\u00e9s|auf einen blick|najwa\u017cniejsze|\u043a\u043e\u0440\u043e\u0442\u043a\u043e|\u0433\u043e\u043b\u043e\u0432\u043d\u0435", full_visible_text[: int(total_vis_chars * 0.25)], re.I)
    )
    has_disambig_table = any(
        bool(re.search(r"\bvs\.?\b|\bversus\b|\b\u043f\u0440\u043e\u0442\u0438\b|\bcontre\b|\bgegen\b|declared vs|promised vs|annonc\u00e9 vs", (tb.get("sample", "") or ""), re.I))
        for tb in tables
    ) or any(
        lvl in (2, 3) and bool(re.search(r"\bvs\.?\b|\bversus\b|\b\u043f\u0440\u043e\u0442\u0438\b", htxt, re.I))
        for lvl, htxt, _ in headings
    )

    h2_h3 = [(lvl, txt, pos) for lvl, txt, pos in headings if lvl in (2, 3) and txt]
    question_headings = [
        txt for _, txt, _ in h2_h3
        if txt.endswith("?") or bool(re.match(r"^(?:how|what|why|when|where|which|who|can|is|are|do|does|\u044f\u043a|\u0449\u043e|\u0447\u043e\u043c\u0443|\u043a\u043e\u043b\u0438|\u0447\u0438|\u0441\u043a\u0456\u043b\u044c\u043a\u0438|comment|quel|combien|pourquoi|wie|was|warum|jak|co|czy|ile)\b", txt, re.I))
    ]

    pronoun_openers = sum(1 for para in paragraphs if PRONOUN_OPENERS_RE.search(para.strip()))
    avg_para_words = round(sum(len(p.split()) for p in paragraphs) / len(paragraphs), 1) if paragraphs else 0.0

    intro_text = main_text[: max(400, int(len(main_text) * 0.3))]

    def _entity_density(txt: str) -> float:
        words = txt.split()
        if len(words) < 30:
            return 0.0
        cap_entities = re.findall(r"(?<![.!?]\s)(?<![.!?])\b[A-Z\u0410-\u042f\u0406\u0407\u0404\u0490][a-z\u0430-\u044f\u0456\u0457\u0454\u0491A-Z\u0410-\u042f\u0406\u0407\u0404\u04900-9-]{2,}\b", txt)
        numbers = re.findall(r"\b\d+(?:[.,]\d+)?%?\b", txt)
        return round(min(45.0, ((len(cap_entities) + len(numbers)) / len(words)) * 100.0), 1)

    intro_entity_pct = _entity_density(intro_text)
    overall_entity_pct = _entity_density(main_text)
    vague_phrases = GENERIC_VAGUE_RE.findall(main_text)

    lang_code = (html_lang.split("-")[0].lower() if html_lang else "en")
    fn_words = FUNCTION_WORDS.get(lang_code, FUNCTION_WORDS["en"])
    tokens_lower = re.findall(r"[a-zA-Z\u0430-\u044f\u0410-\u042f\u0456\u0457\u0454\u0491\u0406\u0407\u0404\u0490\u00e4\u00f6\u00fc\u00df\u00c4\u00d6\u00dc\u0105\u0107\u0119\u0142\u0144\u00f3\u015b\u017a\u017c\u0104\u0106\u0118\u0141\u0143\u00d3\u015a\u0179\u017b\u00e0\u00e2\u00e7\u00e9\u00e8\u00ea\u00eb\u00ee\u00ef\u00f4\u00fb\u00f9\u00fc\u00ff]{2,}", full_visible_text.lower())
    total_tok = len(tokens_lower)
    counts = Counter(tokens_lower)
    top_10 = counts.most_common(10)
    top_3_words = [w for w, _ in top_10[:3]]
    function_words_in_top3 = sum(1 for w in top_3_words if w in fn_words)

    top_commercial = ("", 0, 0.0)
    for w, cnt in counts.most_common(35):
        if w not in fn_words and len(w) >= 4:
            top_commercial = (w, cnt, round((cnt / max(1, total_tok)) * 100.0, 2))
            break

    currency_prefix_hits = len(re.findall(r"\b(?:CA|NZ|AU|US|HK)\$\s?\d", full_visible_text))
    currency_prefix_pct = round((currency_prefix_hits / max(1, total_tok)) * 100.0, 2)

    sentences = [s.strip() for s in re.split(r"[.!?]+(?:\s+|$)", main_text) if len(s.split()) >= 4]
    burstiness_cv = 0.0
    if len(sentences) >= 6:
        lengths = [len(s.split()) for s in sentences]
        mean_l = sum(lengths) / len(lengths)
        if mean_l > 0:
            variance = sum((x - mean_l) ** 2 for x in lengths) / len(lengths)
            burstiness_cv = round(math.sqrt(variance) / mean_l, 2)

    em_dashes = full_visible_text.count("\u2014")
    arrows = full_visible_text.count("\u2192")
    bold_colon_ratio = round((li_bold_colon_count / li_count) * 100.0, 1) if li_count >= 5 else 0.0
    heavy_bold_paras = sum(1 for c in para_strong_counts if c >= 3)
    raw_markdown_leak = bool(re.search(r"\*\*[A-Za-z\u0410-\u042f\u0406\u0407\u0404\u04900-9][^*]{2,40}\*\*|<!--\s*raw HTML omitted\s*-->", full_visible_text + " " + html))

    return {
        "has_answer_block": has_answer_block,
        "first_table_position_pct": first_table_pct,
        "has_early_table_top_18pct": has_early_table,
        "has_disambiguation_table": has_disambig_table,
        "h2_h3_count": len(h2_h3),
        "question_headings_count": len(question_headings),
        "avg_paragraph_words": avg_para_words,
        "pronoun_led_paragraphs": pronoun_openers,
        "intro_entity_density_pct": intro_entity_pct,
        "overall_entity_density_pct": overall_entity_pct,
        "vague_generic_phrases_count": len(vague_phrases),
        "zipf": {
            "total_words_full_page": total_tok,
            "top_5_tokens": top_10[:5],
            "function_words_in_top3": function_words_in_top3,
            "top_commercial_token": top_commercial[0],
            "top_commercial_count": top_commercial[1],
            "top_commercial_pct": top_commercial[2],
            "currency_prefix_hits": currency_prefix_hits,
            "currency_prefix_pct": currency_prefix_pct,
        },
        "anti_ai": {
            "sentence_burstiness_cv": burstiness_cv,
            "em_dash_count": em_dashes,
            "arrow_count": arrows,
            "li_bold_colon_pct": bold_colon_ratio,
            "heavy_bold_paragraphs_3plus": heavy_bold_paras,
            "raw_markdown_or_hugo_omitted_leak": raw_markdown_leak,
        },
    }
