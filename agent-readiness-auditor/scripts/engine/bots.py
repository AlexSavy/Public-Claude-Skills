"""
58 AI Bot Registry (4 classes) & Full RFC 9309 robots.txt Parser + Deep Linter.
Fixes Python stdlib urllib.robotparser bugs (e.g. leading '*' wildcard) and detects
named-group inheritance traps (where any Disallow rule in 'User-agent: *' is silently lost in named AI bot groups),
directives placed before any User-agent, Content-Signal / Content-Usage syntax, and non-ASCII homoglyphs.
"""

from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass, field

# 4 Classes:
# - "search": Search & Answer Engine Indexers (MUST allow for AI search citations)
# - "user_query": Real-time User-Triggered Fetchers & Action Browser Agents (MUST allow for live user queries/tasks)
# - "training": Foundation Model Training Crawlers (Policy choice: allow or block without losing search citations)
# - "scraper": Aggressive / Parasitic Commercial Scrapers (Recommended block or conscious policy)

AI_BOTS: list[dict[str, str]] = [
    # Class A: Search & Answer Indexers (16)
    {"token": "Googlebot", "vendor": "Google", "cls": "search", "ua": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"},
    {"token": "Google-CloudVertexBot", "vendor": "Google", "cls": "search", "ua": "Mozilla/5.0 (compatible; Google-CloudVertexBot)"},
    {"token": "Bingbot", "vendor": "Microsoft", "cls": "search", "ua": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"},
    {"token": "Applebot", "vendor": "Apple", "cls": "search", "ua": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15 (Applebot/0.1; +http://www.apple.com/go/applebot)"},
    {"token": "Bravebot", "vendor": "Brave (feeds Claude)", "cls": "search", "ua": "Mozilla/5.0 (compatible; Bravebot/1.0; +https://search.brave.com/help/bravebot)"},
    {"token": "OAI-SearchBot", "vendor": "OpenAI", "cls": "search", "ua": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)"},
    {"token": "Claude-SearchBot", "vendor": "Anthropic", "cls": "search", "ua": "Mozilla/5.0 (compatible; Claude-SearchBot/1.0; +https://anthropic.com)"},
    {"token": "PerplexityBot", "vendor": "Perplexity", "cls": "search", "ua": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)"},
    {"token": "Amzn-SearchBot", "vendor": "Amazon", "cls": "search", "ua": "Mozilla/5.0 (compatible; Amzn-SearchBot/0.1; +https://developer.amazon.com/support/amazonbot)"},
    {"token": "AzureAI-SearchBot", "vendor": "Microsoft Azure", "cls": "search", "ua": "Mozilla/5.0 (compatible; AzureAI-SearchBot/1.0)"},
    {"token": "meta-webindexer", "vendor": "Meta", "cls": "search", "ua": "Mozilla/5.0 (compatible; meta-webindexer/1.1; +https://developers.facebook.com/docs/sharing/webmasters/web-crawlers)"},
    {"token": "xAI-Grok", "vendor": "xAI", "cls": "search", "ua": "Mozilla/5.0 (compatible; xAI-Grok/1.0)"},
    {"token": "Grok-DeepSearch", "vendor": "xAI", "cls": "search", "ua": "Mozilla/5.0 (compatible; Grok-DeepSearch/1.0)"},
    {"token": "YouBot", "vendor": "You.com", "cls": "search", "ua": "Mozilla/5.0 (compatible; YouBot/1.0; +https://about.you.com/youbot/)"},
    {"token": "ExaSearchBot", "vendor": "Exa", "cls": "search", "ua": "Mozilla/5.0 (compatible; ExaSearchBot/1.0; +https://exa.ai)"},
    {"token": "ShapBot", "vendor": "Parallel", "cls": "search", "ua": "Mozilla/5.0 (compatible; ShapBot/1.0)"},
    # Class B: User-Query & Browser Action Agents (14)
    {"token": "ChatGPT-User", "vendor": "OpenAI", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; ChatGPT-User/1.0; +https://openai.com/bot)"},
    {"token": "Claude-User", "vendor": "Anthropic", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Claude-User/1.0; +https://anthropic.com)"},
    {"token": "Claude-Web", "vendor": "Anthropic", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Claude-Web/1.0; +https://anthropic.com)"},
    {"token": "Perplexity-User", "vendor": "Perplexity", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Perplexity-User/1.0; +https://perplexity.ai)"},
    {"token": "Google-Agent", "vendor": "Google", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Google-Agent/1.0)"},
    {"token": "GoogleAgent-Mariner", "vendor": "Google Mariner", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; GoogleAgent-Mariner/1.0)"},
    {"token": "Gemini-Deep-Research", "vendor": "Google", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Gemini-Deep-Research/1.0)"},
    {"token": "MistralAI-User", "vendor": "Mistral", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; MistralAI-User/1.0)"},
    {"token": "DuckAssistBot", "vendor": "DuckDuckGo", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; DuckAssistBot/1.0; +https://duckduckgo.com/duckassistbot)"},
    {"token": "meta-externalfetcher", "vendor": "Meta", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; meta-externalfetcher/1.1)"},
    {"token": "NovaAct", "vendor": "Amazon", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; NovaAct/1.0)"},
    {"token": "Manus-User", "vendor": "Manus", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Manus-User/1.0)"},
    {"token": "ExaUser", "vendor": "Exa", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; ExaUser/1.0)"},
    {"token": "Shap-User", "vendor": "Parallel", "cls": "user_query", "ua": "Mozilla/5.0 (compatible; Shap-User/1.0)"},
    # Class C: Model Training Crawlers (19)
    {"token": "GPTBot", "vendor": "OpenAI", "cls": "training", "ua": "Mozilla/5.0 (compatible; GPTBot/1.2; +https://openai.com/gptbot)"},
    {"token": "ClaudeBot", "vendor": "Anthropic", "cls": "training", "ua": "Mozilla/5.0 (compatible; ClaudeBot/1.0; +https://anthropic.com)"},
    {"token": "anthropic-ai", "vendor": "Anthropic", "cls": "training", "ua": "Mozilla/5.0 (compatible; anthropic-ai/1.0)"},
    {"token": "Google-Extended", "vendor": "Google", "cls": "training", "ua": "Mozilla/5.0 (compatible; Google-Extended)"},
    {"token": "CloudVertexBot", "vendor": "Google", "cls": "training", "ua": "Mozilla/5.0 (compatible; CloudVertexBot)"},
    {"token": "Applebot-Extended", "vendor": "Apple", "cls": "training", "ua": "Mozilla/5.0 (compatible; Applebot-Extended)"},
    {"token": "CCBot", "vendor": "Common Crawl", "cls": "training", "ua": "CCBot/2.0 (https://commoncrawl.org/faq/)"},
    {"token": "Meta-ExternalAgent", "vendor": "Meta", "cls": "training", "ua": "Mozilla/5.0 (compatible; Meta-ExternalAgent/1.1)"},
    {"token": "FacebookBot", "vendor": "Meta", "cls": "training", "ua": "FacebookBot/1.0"},
    {"token": "Amazonbot", "vendor": "Amazon", "cls": "training", "ua": "Mozilla/5.0 (compatible; Amazonbot/0.1; +https://developer.amazon.com/support/amazonbot)"},
    {"token": "GrokBot", "vendor": "xAI", "cls": "training", "ua": "Mozilla/5.0 (compatible; GrokBot/1.0)"},
    {"token": "DeepSeekBot", "vendor": "DeepSeek", "cls": "training", "ua": "Mozilla/5.0 (compatible; DeepSeekBot/1.0)"},
    {"token": "cohere-ai", "vendor": "Cohere", "cls": "training", "ua": "Mozilla/5.0 (compatible; cohere-ai)"},
    {"token": "cohere-training-data-crawler", "vendor": "Cohere", "cls": "training", "ua": "Mozilla/5.0 (compatible; cohere-training-data-crawler)"},
    {"token": "Ai2Bot", "vendor": "Allen Institute", "cls": "training", "ua": "Mozilla/5.0 (compatible; Ai2Bot)"},
    {"token": "Ai2Bot-Dolma", "vendor": "Allen Institute", "cls": "training", "ua": "Mozilla/5.0 (compatible; Ai2Bot-Dolma)"},
    {"token": "Diffbot", "vendor": "Diffbot", "cls": "training", "ua": "Mozilla/5.0 (Windows; U; Windows NT 5.1; en-US; rv:1.9.1.2) Gecko/20090729 Firefox/3.5.2 (+http://www.diffbot.com)"},
    {"token": "FirecrawlAgent", "vendor": "Firecrawl", "cls": "training", "ua": "FirecrawlAgent/1.0"},
    {"token": "__usage_ai-training", "vendor": "Microsoft Bing", "cls": "training", "ua": "BingAI-Training"},
    # Class D: Aggressive / Commercial Scrapers (9)
    {"token": "Bytespider", "vendor": "ByteDance", "cls": "scraper", "ua": "Mozilla/5.0 (Linux; Android 5.0) AppleWebKit/537.36 (KHTML, like Gecko) Mobile Safari/537.36 (compatible; Bytespider)"},
    {"token": "TikTokSpider", "vendor": "ByteDance", "cls": "scraper", "ua": "TikTokSpider"},
    {"token": "PanguBot", "vendor": "Huawei", "cls": "scraper", "ua": "PanguBot"},
    {"token": "PetalBot", "vendor": "Huawei", "cls": "scraper", "ua": "Mozilla/5.0 (compatible; PetalBot;+https://webmaster.petalsearch.com/site/petalbot)"},
    {"token": "omgili", "vendor": "Webz.io", "cls": "scraper", "ua": "omgili/0.5"},
    {"token": "omgilibot", "vendor": "Webz.io", "cls": "scraper", "ua": "omgilibot/0.4"},
    {"token": "Webzio-Extended", "vendor": "Webz.io", "cls": "scraper", "ua": "Webzio-Extended"},
    {"token": "Timpibot", "vendor": "Timpi", "cls": "scraper", "ua": "Timpibot/0.8"},
    {"token": "Brightbot", "vendor": "Bright Data", "cls": "scraper", "ua": "Brightbot 1.0"},
]

# Live HTTP reachability probe subset (9 high-signal bots across major AI platforms)
LIVE_PROBE_BOT_TOKENS = [
    "Googlebot",
    "Bingbot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "GPTBot",
    "Claude-SearchBot",
    "Claude-User",
    "PerplexityBot",
    "Perplexity-User",
]

OFFICIAL_BOT_CIDR_SOURCES = {
    "OpenAI GPTBot": "https://openai.com/gptbot.json",
    "OpenAI OAI-SearchBot": "https://openai.com/oai-searchbot.json",
    "OpenAI ChatGPT-User": "https://openai.com/chatgpt-user.json",
    "Googlebot": "https://developers.google.com/static/search/apis/ipranges/googlebot.json",
    "Google Special Crawlers": "https://developers.google.com/static/search/apis/ipranges/special-crawlers.json",
    "Google User-Triggered Fetchers": "https://developers.google.com/static/search/apis/ipranges/user-triggered-fetchers.json",
    "Bingbot": "https://www.bing.com/toolbox/bingbot.json",
    "Applebot": "https://search.developer.apple.com/applebot.json",
    "PerplexityBot": "https://www.perplexity.ai/perplexitybot.json",
    "Perplexity-User": "https://www.perplexity.ai/perplexity-user.json",
}

COMMON_TYPOS: dict[str, str] = {
    "chatgpt": "ChatGPT-User or GPTBot",
    "chatgptbot": "GPTBot or ChatGPT-User",
    "openai": "OAI-SearchBot or GPTBot",
    "openaibot": "OAI-SearchBot or GPTBot",
    "oaisearchbot": "OAI-SearchBot",
    "perplexity": "PerplexityBot",
    "claude": "ClaudeBot or Claude-User",
    "claudesearchbot": "Claude-SearchBot",
    "googleextended": "Google-Extended",
    "bing": "Bingbot",
}

CYRILLIC_HOMOGLYPHS = set("\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0423\u0425\u0430\u0432\u0435\u043a\u043c\u043d\u043e\u0440\u0441\u0442\u0443\u0445\u0406\u0456\u0407\u0457\u0404\u0454")


@dataclass
class RobotRule:
    allow: bool
    pattern: str
    line: int


@dataclass
class RobotGroup:
    agents: list[str] = field(default_factory=list)
    rules: list[RobotRule] = field(default_factory=list)
    content_signals: list[dict[str, str]] = field(default_factory=list)
    content_usage: list[str] = field(default_factory=list)
    start_line: int = 0


def _compile_rfc9309_pattern(pattern: str) -> re.Pattern[str]:
    anchored_end = pattern.endswith("$")
    core = pattern[:-1] if anchored_end else pattern
    parts = [re.escape(seg) for seg in core.split("*")]
    regex = "^" + ".*".join(parts) + ("$" if anchored_end else "")
    return re.compile(regex)


def parse_and_lint_robots(raw_text: str, site_origin: str) -> dict:
    """Parse and lint robots.txt according to RFC 9309 + Content-Signal + AI bot rules."""
    lint: list[dict] = []
    sitemaps: list[str] = []
    groups: list[RobotGroup] = []
    rsl_licenses: list[str] = []
    orphan_content_signals: list[dict] = []
    orphan_content_usage: list[str] = []

    if raw_text.startswith("\ufeff") or "\x00" in raw_text:
        lint.append({"code": "bom-or-encoding", "severity": "warning", "line": 1, "detail": "BOM or non-UTF-8 null byte detected at start of robots.txt."})
        raw_text = raw_text.lstrip("\ufeff").replace("\x00", "")

    if len(raw_text.encode("utf-8", errors="ignore")) > 500 * 1024:
        lint.append({"code": "too-large", "severity": "warning", "line": 1, "detail": "robots.txt exceeds RFC 9309 500 KiB parsing limit."})

    head_low = raw_text[:400].lstrip().lower()
    if head_low.startswith("<!doctype html") or head_low.startswith("<html") or "<body" in head_low:
        lint.append({"code": "html-body", "severity": "error", "line": 1, "detail": "HTML document returned instead of plain-text robots.txt."})
        return {
            "valid": False,
            "is_html": True,
            "lint": lint,
            "sitemaps": [],
            "groups_count": 0,
            "content_signals": {"present": False, "in_group": False, "values": [], "problems": ["HTML returned for robots.txt"]},
            "content_usage": [],
            "rsl_licenses": [],
            "bots": {},
            "named_group_leaks": [],
        }

    current_group: RobotGroup | None = None
    last_was_ua = False
    seen_agents_in_separate_groups: dict[str, int] = {}
    known_bot_lower = {b["token"].lower(): b["token"] for b in AI_BOTS}
    known_bot_lower.update({"*": "*", "adsbot-google": "AdsBot-Google", "googlebot-image": "Googlebot-Image", "duckduckbot": "DuckDuckBot", "ahrefsbot": "AhrefsBot", "semrushbot": "SemrushBot", "mj12bot": "MJ12bot", "dotbot": "dotbot", "blexbot": "BLEXBot"})

    for idx, raw_line in enumerate(raw_text.splitlines(), start=1):
        # Check non-ASCII homoglyphs outside comments
        code_part = raw_line.split("#", 1)[0].strip()
        if not code_part:
            continue
        if any(ch in CYRILLIC_HOMOGLYPHS for ch in code_part):
            lint.append({"code": "cyrillic-homoglyph", "severity": "error", "line": idx, "detail": f"Cyrillic homoglyph character in directive: '{code_part[:80]}'"})

        if ":" not in code_part:
            lint.append({"code": "missing-colon", "severity": "error", "line": idx, "detail": f"Line missing ':' separator: '{code_part[:80]}'"})
            continue

        key_raw, val_raw = code_part.split(":", 1)
        key = key_raw.strip().lower()
        val = val_raw.strip()

        if key == "user-agent":
            if not val:
                lint.append({"code": "empty-agent", "severity": "warning", "line": idx, "detail": "Empty User-agent value."})
                continue
            val_low = val.lower()
            if val_low in COMMON_TYPOS and val_low not in known_bot_lower:
                lint.append({
                    "code": "misspelled-agent",
                    "severity": "warning",
                    "line": idx,
                    "detail": f"Non-standard bot token '{val}' — did you mean {COMMON_TYPOS[val_low]}?",
                })
            if not last_was_ua or current_group is None:
                current_group = RobotGroup(agents=[val], start_line=idx)
                groups.append(current_group)
                if val_low in seen_agents_in_separate_groups:
                    lint.append({
                        "code": "duplicate-agent-group",
                        "severity": "info",
                        "line": idx,
                        "detail": f"Duplicate User-agent '{val}' group (also at line {seen_agents_in_separate_groups[val_low]}); RFC 9309 merges them, but some non-compliant parsers only read the first.",
                    })
                else:
                    seen_agents_in_separate_groups[val_low] = idx
            else:
                current_group.agents.append(val)
            last_was_ua = True
            continue

        last_was_ua = False

        if key == "sitemap":
            if not val:
                continue
            sitemaps.append(val)
            parsed_sm = urllib.parse.urlparse(val)
            if not parsed_sm.scheme or not parsed_sm.netloc:
                lint.append({"code": "relative-sitemap", "severity": "warning", "line": idx, "detail": f"Sitemap must be an absolute https:// URL, found '{val}'."})
            elif parsed_sm.scheme != "https":
                lint.append({"code": "non-https-sitemap", "severity": "warning", "line": idx, "detail": f"Sitemap uses '{parsed_sm.scheme}://' instead of 'https://': '{val}'."})
            elif site_origin:
                site_host = urllib.parse.urlparse(site_origin).netloc.lower().lstrip("www.")
                sm_host = parsed_sm.netloc.lower().lstrip("www.")
                if site_host and sm_host and site_host != sm_host:
                    lint.append({"code": "foreign-sitemap-host", "severity": "error", "line": idx, "detail": f"Sitemap points to different domain '{parsed_sm.netloc}' (leftover template bug)."})
            continue

        if key in ("allow", "disallow"):
            if current_group is None:
                lint.append({"code": "rule-before-agent", "severity": "error", "line": idx, "detail": f"'{key_raw}: {val}' appears before any User-agent line."})
                continue
            if key == "disallow" and val == "":
                # Empty Disallow means allow everything
                current_group.rules.append(RobotRule(allow=True, pattern="/", line=idx))
            elif val:
                current_group.rules.append(RobotRule(allow=(key == "allow"), pattern=val, line=idx))
            continue

        if key == "content-signal":
            parsed_cs, probs = _parse_content_signal(val, idx)
            for p in probs:
                lint.append({"code": "content-signal-syntax", "severity": "warning", "line": idx, "detail": p})
            if current_group is None:
                lint.append({
                    "code": "content-signal-outside-group",
                    "severity": "warning",
                    "line": idx,
                    "detail": "Content-Signal placed before first User-agent line (must sit inside a User-agent group).",
                })
                orphan_content_signals.append(parsed_cs)
            else:
                current_group.content_signals.append(parsed_cs)
            continue

        if key == "content-usage":
            if current_group is None:
                orphan_content_usage.append(val)
                lint.append({"code": "content-usage-outside-group", "severity": "warning", "line": idx, "detail": "Content-Usage placed before first User-agent line."})
            else:
                current_group.content_usage.append(val)
            continue

        if key in ("license", "rsl"):
            rsl_licenses.append(val)
            continue

        if key not in ("crawl-delay", "host", "clean-param", "noindex"):
            lint.append({"code": "unknown-directive", "severity": "info", "line": idx, "detail": f"Non-standard directive '{key_raw}'."})
        elif key == "noindex":
            lint.append({"code": "deprecated-robots-noindex", "severity": "warning", "line": idx, "detail": "Google unsupported 'Noindex:' directive in robots.txt (use meta robots or X-Robots-Tag instead)."})

    # Check conflicting identical-path Allow + Disallow inside same group
    for g in groups:
        allows = {r.pattern for r in g.rules if r.allow}
        disallows = {r.pattern for r in g.rules if not r.allow}
        overlap = allows & disallows
        for pat in overlap:
            if pat != "/":
                lint.append({
                    "code": "allow-disallow-same-path",
                    "severity": "warning",
                    "line": g.start_line,
                    "detail": f"Group {g.agents} has both Allow and Disallow for '{pat}' (RFC 9309 resolves tie to Allow).",
                })

    # Evaluate rules for every known AI bot on '/', '/llms.txt', and ALL Disallow patterns declared in 'User-agent: *'
    wildcard_rules = _collect_rules_for_token("*", groups, fallback_wildcard=False)[0]
    wildcard_disallows: list[str] = []
    for wr in wildcard_rules:
        if not wr.allow and wr.pattern and wr.pattern != "/":
            if wr.pattern not in wildcard_disallows:
                wildcard_disallows.append(wr.pattern)

    def _sample_path_for_disallow(pat: str) -> str:
        core = pat.rstrip("$").replace("*", "sample")
        if not core.startswith("/"):
            core = "/" + core
        if core.endswith("/"):
            return core + "probe-check"
        return core

    wildcard_probe_targets: list[tuple[str, str]] = []
    for pat in wildcard_disallows[:15]:
        sp = _sample_path_for_disallow(pat)
        if not evaluate_rules(wildcard_rules, sp)[0]:
            wildcard_probe_targets.append((pat, sp))

    bots_verdict: dict[str, dict] = {}
    named_group_leaks: list[str] = []
    leaked_wildcard_patterns: list[str] = []

    for bot in AI_BOTS:
        tok = bot["token"]
        rules, matched_group_label, is_named = _collect_rules_for_token(tok, groups, fallback_wildcard=True)
        allowed_root, deciding_rule = evaluate_rules(rules, "/")
        allowed_llms, _ = evaluate_rules(rules, "/llms.txt")

        bot_leaked_pats: list[str] = []
        if is_named:
            for pat, sample_p in wildcard_probe_targets:
                if evaluate_rules(rules, sample_p)[0]:
                    bot_leaked_pats.append(pat)
                    named_group_leaks.append(f"{tok} (missing Disallow: {pat})")
                    if pat not in leaked_wildcard_patterns:
                        leaked_wildcard_patterns.append(pat)

        bots_verdict[tok] = {
            "token": tok,
            "vendor": bot["vendor"],
            "class": bot["cls"],
            "allowed_root": allowed_root,
            "allowed_llms_txt": allowed_llms,
            "leaked_wildcard_disallows": bot_leaked_pats,
            "group": matched_group_label,
            "is_explicitly_named": is_named,
            "deciding_rule": deciding_rule,
        }

    all_cs = [cs for g in groups for cs in g.content_signals]
    cs_problems = [i["detail"] for i in lint if i["code"].startswith("content-signal")]

    return {
        "valid": not any(i["severity"] == "error" for i in lint),
        "is_html": False,
        "has_directives": len(groups) > 0 or len(sitemaps) > 0,
        "lint": lint,
        "sitemaps": sitemaps,
        "groups_count": len(groups),
        "wildcard_disallows": wildcard_disallows,
        "leaked_wildcard_patterns": leaked_wildcard_patterns,
        "named_group_leaks": named_group_leaks,
        "content_signals": {
            "present": bool(all_cs or orphan_content_signals),
            "in_group": bool(all_cs) and not bool(orphan_content_signals),
            "values": all_cs + orphan_content_signals,
            "problems": cs_problems,
        },
        "content_usage": [cu for g in groups for cu in g.content_usage] + orphan_content_usage,
        "rsl_licenses": rsl_licenses,
        "bots": bots_verdict,
    }


def _parse_content_signal(val: str, line: int) -> tuple[dict[str, str], list[str]]:
    out: dict[str, str] = {}
    problems: list[str] = []
    valid_keys = {"search", "ai-input", "ai-train"}
    for part in val.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            problems.append(f"Line {line}: malformed Content-Signal token '{part}' (expected key=yes|no).")
            continue
        k, v = [x.strip().lower() for x in part.split("=", 1)]
        if k not in valid_keys:
            problems.append(f"Line {line}: unknown Content-Signal key '{k}' (expected search, ai-input, ai-train).")
        if v not in ("yes", "no"):
            problems.append(f"Line {line}: invalid Content-Signal value '{v}' for '{k}' (expected yes or no).")
        out[k] = v
    return out, problems


def _collect_rules_for_token(token: str, groups: list[RobotGroup], fallback_wildcard: bool = True) -> tuple[list[RobotRule], str, bool]:
    tok_low = token.lower()
    named_rules: list[RobotRule] = []
    for g in groups:
        if any(a.lower() == tok_low for a in g.agents):
            named_rules.extend(g.rules)
    if named_rules or any(any(a.lower() == tok_low for a in g.agents) for g in groups):
        return named_rules, token, True
    if not fallback_wildcard:
        return [], "none", False
    wc_rules: list[RobotRule] = []
    has_wc = False
    for g in groups:
        if any(a.strip() == "*" for a in g.agents):
            has_wc = True
            wc_rules.extend(g.rules)
    return wc_rules, ("*" if has_wc else "default-allow"), False


def evaluate_rules(rules: list[RobotRule], path: str) -> tuple[bool, str | None]:
    """RFC 9309 longest-match rule evaluation; Allow wins ties."""
    best_len = -1
    best_allow = True
    best_rule: str | None = None
    for r in rules:
        rx = _compile_rfc9309_pattern(r.pattern)
        if rx.search(path):
            plen = len(r.pattern)
            if plen > best_len or (plen == best_len and r.allow and not best_allow):
                best_len = plen
                best_allow = r.allow
                best_rule = f"{'Allow' if r.allow else 'Disallow'}: {r.pattern} (L{r.line})"
    if best_len == -1:
        return True, None
    return best_allow, best_rule


def check_bot_on_paths(raw_robots: str, site_origin: str, paths: list[str]) -> dict[str, dict[str, bool]]:
    """Evaluate key search & user-query bots across every sampled URL path."""
    # Quick helper for per-URL crawlability verification
    parsed = parse_and_lint_robots(raw_robots, site_origin)
    if parsed.get("is_html"):
        return {}
    # Re-parse groups lightly via internal structure
    groups: list[RobotGroup] = []
    cur: RobotGroup | None = None
    last_ua = False
    for idx, line in enumerate(raw_robots.splitlines(), 1):
        cp = line.split("#", 1)[0].strip()
        if ":" not in cp:
            continue
        k, v = [x.strip() for x in cp.split(":", 1)]
        kl = k.lower()
        if kl == "user-agent" and v:
            if not last_ua or cur is None:
                cur = RobotGroup(agents=[v], start_line=idx)
                groups.append(cur)
            else:
                cur.agents.append(v)
            last_ua = True
        else:
            last_ua = False
            if cur is not None and kl in ("allow", "disallow"):
                if kl == "disallow" and v == "":
                    cur.rules.append(RobotRule(True, "/", idx))
                elif v:
                    cur.rules.append(RobotRule(kl == "allow", v, idx))

    key_tokens = [b["token"] for b in AI_BOTS if b["cls"] in ("search", "user_query")]
    matrix: dict[str, dict[str, bool]] = {}
    for p in paths:
        matrix[p] = {}
        for tok in key_tokens:
            rules, _, _ = _collect_rules_for_token(tok, groups, True)
            matrix[p][tok] = evaluate_rules(rules, p)[0]
    return matrix
