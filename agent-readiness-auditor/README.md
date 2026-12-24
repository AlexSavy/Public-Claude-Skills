# AI Agent Readiness Auditor (`agent-readiness-auditor` v3.2)

Universal, **CMS-agnostic**, **100% Deterministic Auto-from-URL** AI Agent Readiness skill & self-hosted Web/API/MCP scanner for **Claude Code** and **Antigravity** (Windows, macOS, Linux).

Given **only a public website URL**, the pure Python 3.10+ stdlib engine (`scripts/engine/`, `0` `pip` or `npm` packages) + real desktop **Google Chrome CDP** (`scripts/engine/cdp_agent_view.py`) executes **102 reproducible checks across 8 engineering layers** — requiring **zero server logs, zero dashboard logins (GSC/Cloudflare/Bing), and zero subjective LLM guesswork**.

> **Single-Task Scope (`1 skill = 1 task`):** Performs a 100% Read-Only AI Agent Readiness audit (58 AI bots & RFC 9309 `robots.txt` linter, multi-request WAF stability, Token Cost, 5-layer JSON-LD, visible desktop Chrome CDP SSR-vs-JS + Accessibility Tree + WebMCP, MCP/A2A/ARD/OAuth/UCP protocols, AEO/Zipf citability, and 8-surface Prompt-Injection / `U+E0000` / Secret-Leak safety). Never modifies site files, settings, or DNS, and never submits forms.
>
> **CMS Compatibility:** Works seamlessly across **WordPress** (Yoast / Rank Math), **Shopify**, **Webflow**, **Next.js / React**, **Hugo**, **Joomla**, **Drupal**, and any custom web or SaaS stack.
>
> **Language Policy:** All skill files, prompts, CLI commands, chat scorecards, and generated `.md` deliverables are strictly in **English** (while auditing target websites in any language).

---

## Key Capabilities (`102` Deterministic URL Checks)

1. **Dual-Layer Scoring (`Level 0..5` + `0–100` Engineering Scores + Hard Safety Gate):**
   - **Peec 5-Level Maturity Ladder:** `Level 0: Turned Away` -> `Level 1: Reachable` -> `Level 2: Findable` -> `Level 3: Readable` -> `Level 4: Operable` -> `Level 5: Transactable` (driven by 9 strict boolean `Gate` checks and automatic site-archetype `N/A` detection).
   - **Four Weighted `0–100` Sub-Scores:** `Access & Discovery (35%)`, `Readability & Token Efficiency (30%)`, `Actionability & Browser A11y Tree (20%)`, `Citability & Authenticity (15%)`.
   - **Hard Safety Penalty Gate (`S01–S05`):** Adds `0` inflation points when clean; subtracts `-18` points per `P0 FAIL` (`-5` per `WARN`) and forces `NOT READY (P0 BLOCKERS)`.
2. **Block 1 — Reachable (`R01–R18`, 18 checks):** Multi-request jitter stability on `/robots.txt` & `/`, full RFC 9309 `robots.txt` linter (catching named-group wildcard `Disallow` inheritance leaks across `/admin/`, `/account/`, `/checkout/`, `/api/`, rules before `User-agent`, bot typos, Cyrillic homoglyphs), 58 AI bots across 4 policy classes, live 9-bot UA WAF & content-parity probes, HTTP-200 `"One moment, please"` challenge detection, JA3/JA4 non-browser TLS parity, burst resilience, TLS/HSTS, single-hop canonical convergence, Bing `noarchive`/`ai-grounding`, `Content-Signal`, `TDMRep`, and `Web Bot Auth`.
3. **Block 2 — Findable (`F01–F17`, 17 checks):** `noindex` & duplicate `<head>` detection, `Disallow + noindex` conflict check, XML sitemap & `sitemap_index` parsing (including Yoast/Rank Math prefixed namespaces), `<lastmod>` uniformity trap detection, honest `404/410` on pages and `/.well-known/*` (anti-SPA catch-all), raw-HTML vs Chrome JS navigation parity (`>= 80%`, supporting minified unquoted `href=/path`), in-page `#anchor` DOM verification, `/index.html` duplicate prevention, live `hreflang` target checks, `/llms.txt` (`llmstxt.org` v1/v2) + live `200 OK` link verification, RFC 8288 HTTP `Link:` target verification, `/sitemap.md`, and `_agents.<domain>` DNS-AID.
4. **Block 3 — Readable (`D01–D11` & `M01–M15`, 26 checks):** Raw-HTML vs Chrome CDP prose (`>= 80%`), table, and price-token parity, `opacity:0` stuck reveal detection, 5-bucket Token Cost analyzer (`main`, `boilerplate`, `markup`, `scripts`, `styles_and_svg` -> `content_share_pct >= 10%`, `starts_at_token <= 8,000`), `<main>` landmarks, `max-snippet:-1`, Markdown Content Negotiation (`Accept: text/markdown` + mandatory **`Vary: Accept`**), `.md` URL mirrors, `/llms-full.txt`, `.vtt`/`.csv` checks, 5-layer Schema.org `JSON-LD` (zero double-escaping, `Organization` `@id`/`logo`, live `sameAs` `200 OK`, `FAQPage` & `AggregateRating` DOM parity, `potentialAction`), `H1->H2->H3` outline, unique `<title>`/`description`, live `og:image`, BCP-47 `<html lang>` vs text stopwords, `alt`/SVG titles, editorial timestamps, descriptive anchors, and `<th>` tables.
5. **Block 4 & 5 — Operable & Transactable (`A01–A08`, `P01–P12`, `T01–T04`, 24 checks):** Live Chrome CDP Accessibility Tree control names, `"Learn more" x 10` duplicate CTA ambiguity, `<div onclick>` & `href="#"` detection, ARIA/tabindex/zoom/refresh integrity, `CLS <= 0.10` & `375px`/`1440px` overflow, form `<label>` & `>=16px` mobile inputs, Read-Only calculator `0/-1/empty` `NaN`/`Infinity` boundary probe, public-page CAPTCHA detection, and *Discover-Then-Validate* checks for `WebMCP`, `api-catalog`, `OpenAPI`, `MCP Server Card` + `POST /mcp` JSON-RPC `initialize`, `A2A`, `Agent Skills`, `auth.md`, `ARD`, `OAuth 2.0` (`PKCE S256`), `agents.json`, `NLWeb`, `security.txt`, `Product/Offer` parity, `/pricing`, `UCP`, and `ACP`/`x402`.
6. **Block 6 — Citable & Authentic (`C01–C09`, 9 checks):** Ski-Ramp Answer Block / early `<table>` (`<= 18%`), quantitative Intro Named-Entity & Numeric Density (`>= 12%`), Query Fan-Out question `H2/H3`s & Disambiguation (`A vs B`) tables, self-contained paragraph chunks (`0` pronoun openers), Full-Page Zipf's Law organicity, Anti-AI text & formatting forensics, live outbound citation `404` checks + `MX/SPF/DMARC` email DNS, **in-memory binary Image C2PA / EXIF / XMP / PNG-chunk AI provenance (`C08`)**, and **bounded 256 KB HTTP Range Video ISOBMFF/MP4 & WebM C2PA / synthetic container provenance (`C09`)**.
7. **Block 7 & 8 — Safe & Technical Overlays (`S01–S05`, `G01–G03`, 8 checks):** 8-surface hidden Prompt-Injection scanner, `U+E0000–U+E007F` Unicode Tag ASCII decoder + Bidi + zero-width watermarks, redacted secret-leak scanner + `/.env`, `/.git/HEAD`, `/wp-config.php.bak`, `/data/leads.jsonl` exposure probes, Safe Browsing `input[type=password]` phishing gate, `rel="ugc"` + security headers, tracked outbound redirect hygiene (when present), WordPress `/wp/v2/users` author-enumeration protection, and Google Preferred Sources `?q=` hygiene.
8. **One-Time Community Review & SEO Newsletter Window (`scripts/community_feedback.py`):** Opened strictly once per machine at the end of Step 3 (marked in `~/.public-claude-skills/feedback_state.json` only after `/rendered` loads; zero automatic transmission unless you click **Submit**).

---

## Quick Start (Copy & Paste Directly into Claude Code)

### Option A — 1-Prompt Install + Launch (Fresh Machine, Zero Placeholders to Edit)
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills into a short path (such as ~/Public-Claude-Skills with git -c core.longpaths=true on Windows) if not already cloned, copy the agent-readiness-auditor folder into my local ~/.claude/skills/agent-readiness-auditor directory, and run the agent-readiness-auditor workflow. Start with the environment check, then ask me for the website URL I want to audit. After delivering the 102-check scorecard, Markdown audit report, and developer fix specification, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

### Option B — Direct Audit When Already Installed
```text
/agent-readiness-auditor https://example.com
```
or:
```text
Run the agent-readiness-auditor skill on https://example.com. Give me the Peec Maturity Level (0-5), the 0-100 sub-scores, token efficiency breakdown, and top prioritized fixes in chat, and generate AUDIT_AGENT_READINESS and AGENT_FIX_SPEC Markdown reports. After the audit, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

---

## Manual CLI Installation

### Claude Code (CLI & VS Code Extension)
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\agent-readiness-auditor" "$env:USERPROFILE\.claude\skills\agent-readiness-auditor"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  mkdir -p ~/.claude/skills
  cp -R Public-Claude-Skills/agent-readiness-auditor ~/.claude/skills/
  ```

### Antigravity
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.gemini\config\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\agent-readiness-auditor" "$env:USERPROFILE\.gemini\config\skills\agent-readiness-auditor"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  mkdir -p ~/.gemini/config/skills
  cp -R Public-Claude-Skills/agent-readiness-auditor ~/.gemini/config/skills/
  ```

---

## Direct CLI & Self-Hosted Web / REST API / MCP Server Usage

```bash
# 1. Environment & Chrome CDP preflight
python3 scripts/check_env.py

# 2. Fast deterministic scan (~40s, 5 pages, visible desktop Google Chrome CDP)
python3 scripts/audit_agent_readiness.py --url "https://example.com" --mode fast --out-dir "./audits/example.com"

# 3. Full deterministic scan (~80s, 8 pages, 4 Chrome CDP templates) + Competitor Benchmark
python3 scripts/audit_agent_readiness.py --url "https://example.com" --mode full --compare "https://competitor.com" --out-dir "./audits/example.com"

# 4. Launch Self-Hosted Web UI + REST API + Streamable HTTP MCP Server
python3 scripts/serve_web_api.py --host 127.0.0.1 --port 8787

# 5. Register as an HTTP MCP tool in Claude Code
claude mcp add --transport http agent-readiness http://127.0.0.1:8787/mcp
```
*(Use `python` on Windows PowerShell if `python3` is not aliased.)*

---

## Directory Structure

```text
agent-readiness-auditor/
├── SKILL.md                              # Claude Code & Antigravity workflow ($ARGUMENTS aware)
├── README.md                             # Installation, CLI flags, and Web/REST/MCP server guide
├── scripts/
│   ├── check_env.py                      # OS, WSL2, Python 3.10+, and Google Chrome CDP preflight
│   ├── audit_agent_readiness.py          # Main CLI auditor (compact stdout JSON + full disk reports)
│   ├── build_readiness_report.py         # Generates AUDIT_AGENT_READINESS_*.md & AGENT_FIX_SPEC_*.md
│   ├── serve_web_api.py                  # Standalone Web UI + REST API + Streamable HTTP MCP Server
│   ├── community_feedback.py             # Strictly one-time local review & newsletter opt-in modal
│   └── engine/                           # Isolated zero-dependency Python 3.10+ engine (v3.2.0)
│       ├── __init__.py                   # Schema version 3.2.0 (102 deterministic URL checks)
│       ├── bots.py                       # 58 AI bots (4 classes) & RFC 9309 robots.txt deep linter
│       ├── http_probe.py                 # SSRF guard, jitter stability, Range probe, 9-bot UA parity, sitemap
│       ├── protocols.py                  # llms.txt v2, Link headers, MCP, A2A, ARD, OAuth, UCP, DoH DNS
│       ├── tokens_aeo.py                 # 5-bucket token cost, 5-layer JSON-LD, AEO/RAG, Full-Page Zipf
│       ├── media_forensics.py            # Binary Image & Video C2PA / neural provenance & EXIF/Range hygiene
│       ├── safety.py                     # 8-surface prompt injection, U+E0000 decoder, redacted secret scan
│       ├── cdp_agent_view.py             # Pure-stdlib WebSocket Chrome CDP SSR-vs-JS, A11y Tree & WebMCP
│       ├── scorer.py                     # Exact 102 checks -> Peec Level 0..5 + 0-100 scores + Safety Gate
│       └── runner.py                     # Stateless scan orchestrator & Coding-Agent Fix Prompt builder
└── references/
    ├── 01-checks-and-scoring.md          # Complete 102-check specification & exact scoring formulas
    ├── 02-ai-bots-and-protocols.md       # 58 AI bot classes & Discover-Then-Validate protocol schemas
    └── 03-cms-remediation-recipes.md     # Copy-paste fixes for Cloudflare, Nginx, Apache, WP, Next.js, Shopify, Hugo
```
