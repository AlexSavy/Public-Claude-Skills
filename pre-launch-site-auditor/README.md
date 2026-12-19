# Pre-Launch Site Auditor (`pre-launch-site-auditor`)

Single-task, **CMS-agnostic**, **100% Read-Only** **final pre-production Release Gate (`GO / CONDITIONAL GO / NO-GO`)** skill for **Claude Code** and **Antigravity** (Windows / macOS / Linux). Run it as your **last check before deploying or launching any website to production** — covering **13 sections and 106 universal checks** and delivering a scannable executive summary in chat plus comprehensive Markdown reports with **plain-English business/SEO explanations for site owners** and **CMS-tailored fix instructions for developers**:

- **Automatic Environment & Browser Readiness Check (`Step 0.0`):** Runs `scripts/check_env.py` on startup, auto-detects **native `Claude in Chrome` (`claude --chrome`)**, **Playwright MCP**, **Antigravity's browser agent**, or pure zero-dependency HTTP mode, and flags WSL2 vs. native OS nuances automatically.
- **13-Section (`106`-Check) Read-Only Scanner (`scripts/audit_site.py` — Pure Python 3.10+ Stdlib):**
  1. **Links, CTAs & Outbound Redirects:** Dead `href="#"` anchors, `%22` quote leaks, `<main>` orphan pages, generic `'click here'` anchors, and `/go/` or `/out/` `302` + `X-Robots-Tag: noindex` + `rel="nofollow sponsored"` checks.
  2. **Forms, Modals & Data Security:** Unexpected `input[type=password]` phishing-flag risks, pre-checked GDPR checkboxes, `<aside role="dialog">` ARIA bugs, and public exposure probes (`/.env`, `/.git/HEAD`, `/data/leads.jsonl`, `/wp-config.php.bak`).
  3. **Layout, Mobile UX (`320–1440px`) & iOS Safari/WebKit:** Horizontal overflow across `320/375/768/1024/1440px`, `375×812` H1 + primary CTA above the fold, `<16px` input auto-zoom traps in iOS Safari, WebKit `backdrop-filter` mobile-drawer clipping, inline `<svg>` `width/height`, and Windows-breaking Unicode flag emojis.
  4. **Fonts, Media, Icons & Read-Only EXIF / C2PA Forensics:** Google Fonts `%2b` HTTP 400 errors, `.mp4` files disguised as `.jpg`, LCP `fetchpriority="high"`, `/favicon.ico` (`48×48` multiple), PWA manifest parity, and **non-destructive in-memory binary EXIF / XMP / C2PA / Neural inspection** (`NO_META` vs `HAS_META` vs `AI_NEURAL` + private `GPS` leak alerts).
  5. **Calculators, Filters & Interactive Widgets:** SSR crawlable HTML, clean non-bloated filter URLs, and boundary edge-case testing (`0`, negative, empty, `Reset`).
  6. **Copy, Localization & Content Integrity:** Leftover placeholders (`TODO`, `lorem ipsum`, `[INSERT]`, `{page_url}`, `<!-- raw HTML omitted -->`), accidental 4-space `<pre><code>` HTML blocks, UTF-8 mojibake, single `H1`, and thin-page detection (`<300` words).
  7. **Anti-AI Forensics (10 Dedicated Checks):**
     - **Em-dash overuse (`—`, `U+2014`) & formulaic arrow chains (`→`, `U+2192`)** across prose, headings, tables, `alt`, `Title/Description`, and `JSON-LD`;
     - **LLM Formatting Tells:** cloned `<li><strong>Term:</strong> explanation` lists, `3+` `<strong>` tags in a single paragraph, unrendered `**Markdown**` / `###` / `[text](url)`, and English `Title Case` headings on non-English pages;
     - **Hidden Zero-Width LLM Unicode Watermarks:** `U+200B`, `U+200C`, non-emoji `U+200D`, `U+2060`, `U+00AD`, mid-file `U+FEFF`;
     - **Sentence Burstiness (`CV < 0.32`), Stock AI Clichés** (EN/DE/FR/PL/UK), and **Zipf's Law Keyword Over-Stuffing (`> 3.3%`)**;
     - **Vibecoding Leaks & Fictional Contacts:** `// Simulated API`, `// Placeholder`, `example@example.com`, `+1 (555)`, `123 Main St`, `Acme Corp`, `John Doe / Jane Smith`;
     - **Visual 'AI-Slop' & Fake FOMO:** CSS `background-clip: text` gradient headings, decorative UI emojis (`🚀✨⚡🔒💎🔥`) instead of SVGs, `>12` pill badges (`border-radius: 9999px`), stretched aspect ratios, and fake `'4,512 users online'` counters;
     - **Indirect AI-Image Footprints (Even Without EXIF):** `ChatGPT_Image` / `DALL-E` / `ComfyUI_` / UUID filenames, raw uncropped generator canvases (`1024×1024`, `1792×1024`, `1344×768`), hotlinked `unsplash.com` / `pravatar.cc` / `picsum.photos` placeholders, and primitive code-drawn `<svg>` diagrams;
     - **Hallucinated External Citations (`404 / NXDOMAIN`)**, unlinked `'Trustpilot 4.9★'` claims, and `Title` vs. footer `©` year mismatches.
  8. **Indexing Readiness, Meta & Schema.org (`JSON-LD`):** Production `noindex` leaks, single `<head>`, self-referencing `canonical`, live `Googlebot` / `Bingbot` / `OAI-SearchBot` WAF challenge probes, `sitemap.xml` `<lastmod>` authenticity, `JSON-LD` double-escaping, live `Organization.sameAs`, reciprocal `hreflang`, and true HTTP `404` templates.
  9. **Index Analysis & Cannibalization Matrix (`[P0]`):** Live `site:` Index Bloat / Index Gap comparison, pairwise **On-Page `Title` & `H1` Jaccard Cannibalization Matrix (`>=60%`)**, and optional Google Search Console `Query × Page` CSV analysis (`--gsc-csv`).
  10. **`robots.txt`, `llms.txt` & AI Crawlers:** `Disallow + meta noindex` conflict detection, explicit AI search bot rules (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`), `Content-Signal`, and `/llms.txt` + `/llms-full.txt` (`200 OK`, `text/plain`).
  11. **Server, DNS, SSL & HTTP Infrastructure:** Cross-platform Google DoH DNS checks (`A`, `NS`, duplicated `domain.tld.domain.tld` zone bug), SSL expiry, single-hop `301/308` redirects (`http://`, `www`, `/index.html`), HTTP security headers (`HSTS`, `nosniff`, `Referrer-Policy`), directory-listing protection (`Index of /`), and Gzip/Brotli compression.
  12. **Domain Email DNS & Contact Address Health (Zero Credentials Needed):** Live external DNS verification of `MX` host resolution, single-record `SPF` (`PermError` & `+all` checks), `DKIM` (common selectors), `DMARC`, and live `MX` verification for every `mailto:` address published on the site.
  13. **PageSpeed Insights, Console & Code Security:** Live Google PageSpeed Insights API (`Mobile` + `Desktop` scores, `LCP`, `CLS`, `TBT`, transfer weight, render-blocking count) and redacted client-side secret-leak scanning.
- **Two Structured `.md` Deliverables + Chat Summary on Every Run:**
  1. **Executive Chat Summary** highlighting the Release Verdict (`GO / CONDITIONAL GO / NO-GO`), `P0/P1/WARN` counts, and key findings by category;
  2. **`AUDIT_REPORT_<domain>_<date>.md`** — Complete 13-section diagnostic report containing an embedded **Site-Owner & Developer Reference Guide** (*Why It Matters* + *Measured Evidence* + *CMS-Agnostic How-To-Fix* + *Definition of Done*), Per-Page Anti-AI table, Cannibalization matrix, and Read-Only EXIF/C2PA table;
  3. **`FIX_SPEC_<domain>_<date>.md`** — Clean prioritized (`P0` -> `P1` -> `WARN`) engineering ticket specification ready to hand directly to a developer or coding agent.
- **One-Time Community Review & SEO Newsletter Modal:** Opens strictly once per machine (`~/.public-claude-skills/feedback_state.json`) with a unified `1–5★` review form (delivered directly to Alex's GitHub Issues under the `feedback` label — keeping user email private) and an explicit opt-in checkbox for Alex Savy's practical SEO & AI GEO newsletter (`https://alexsavy.com/`).

> **Single-Task Scope (`1 skill = 1 task`):** Final 100% Read-Only pre-launch / pre-production Release Gate before going live (technical, Anti-AI, SEO/index, cannibalization, EXIF/C2PA, DNS/SSL/email authentication, and PageSpeed). Never modifies remote or local website files.
>
> **CMS Compatibility:** Auto-detects and supports **WordPress** (Yoast / Rank Math), **Shopify**, **Webflow**, **Next.js / React**, **Joomla**, **Drupal**, and any custom/static web stack — requiring only a public URL (zero server or mailbox access needed).
>
> **Language Policy:** All skill files, prompts, CLI commands, chat summaries, and generated `.md` reports are strictly in **English** (while auditing target websites in any language).

---

## Quick Start (Copy & Paste Directly into Claude Code)

Paste either prompt below directly into **Claude Code** (`claude --chrome` in your terminal or the VS Code Claude Code extension):

### Option A — 1-Prompt Install + Launch (Fresh Machine, Zero Placeholders to Edit)
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills (if not already cloned), copy the pre-launch-site-auditor folder into my local ~/.claude/skills/pre-launch-site-auditor directory, and run the pre-launch-site-auditor workflow. Start with the environment check, then ask me for the staging or production website URL I want to verify before going live.
```

### Option B — Direct Pre-Launch Audit When Already Installed
```text
Run the pre-launch-site-auditor skill on https://example.com. Execute the full 13-section Read-Only pre-production check, give me a concise GO/NO-GO executive summary of all issues found in chat, and generate the full Markdown audit report (with site-owner explanations and developer fix guide) plus the prioritized engineering fix specification.
```

---

## Manual CLI Installation

### Claude Code (CLI / VS Code)
- **Windows (PowerShell):**
  ```powershell
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
  Copy-Item -Recurse -Force "Public-Claude-Skills\pre-launch-site-auditor" "$env:USERPROFILE\.claude\skills\pre-launch-site-auditor"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  mkdir -p ~/.claude/skills
  cp -R Public-Claude-Skills/pre-launch-site-auditor ~/.claude/skills/
  ```

For interactive mobile/desktop UX checks alongside the HTTP/DNS/EXIF scanner, use **either** browser mode (auto-detected):
- **Option 1 — Native `Claude in Chrome` (Recommended — zero MCP setup):** Install the official **Claude in Chrome** extension (`https://claude.ai/chrome`) and run `claude --chrome`.
- **Option 2 — Playwright MCP:**
  ```bash
  claude mcp add playwright -- npx @playwright/mcp@latest
  ```

### Antigravity
- **Windows (PowerShell):**
  ```powershell
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  Copy-Item -Recurse -Force "Public-Claude-Skills\pre-launch-site-auditor" "$env:USERPROFILE\.gemini\config\skills\pre-launch-site-auditor"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  cp -R Public-Claude-Skills/pre-launch-site-auditor ~/.gemini/config/skills/
  ```

---

## Standalone CLI Usage (Direct Python Execution)

You can also invoke the zero-dependency scanner directly from any terminal:

```bash
python ~/.claude/skills/pre-launch-site-auditor/scripts/audit_site.py \
  --url "https://example.com" \
  --output both \
  --out-dir "./audits/example.com"
```

Optional flags:
- `--gsc-csv ./gsc_queries_pages.csv` — Analyze Google Search Console `Query × Page` export for live `>=15%` impression-splitting cannibalization.
- `--old-names "StarterTheme,OldBrand"` — Flag any leftover occurrences of legacy template or brand names.
- `--max-pages 100` / `--max-images 80` — Adjust sitemap crawl and binary EXIF inspection limits.
- `--skip-pagespeed` — Skip the Google PageSpeed Insights API query for ultra-fast local runs (or set `PAGESPEED_API_KEY` via `templates/env.pagespeed.example` to avoid anonymous public API rate limits).

---

## Directory Structure

```text
pre-launch-site-auditor/
├── README.md                                   # Standalone install, Quick Start & CLI guide
├── SKILL.md                                    # Main cross-platform Phase 0–3 Pre-Launch Release Gate runbook
├── references/
│   ├── 01-checklist-106-rules.md               # All 106 pre-launch checks across 13 universal sections
│   ├── 02-exif-and-ai-media-guide.md           # Read-Only EXIF (NO_META/HAS_META), C2PA & AI-image forensics
│   └── 03-cms-remediation-guide.md             # WordPress, Shopify, Webflow, Next.js, Joomla & Nginx/Apache fixes
├── scripts/
│   ├── check_env.py                            # OS, WSL2, Python, Chrome & browser-driver preflight check
│   ├── audit_site.py                           # Zero-dependency 13-section Read-Only scanner & .md generator
│   ├── viewport_probe.py                       # Optional Playwright multi-viewport (320–1440px) & Visual AI probe
│   └── community_feedback.py                   # Strictly one-time GitHub review & Alex Savy newsletter modal
└── templates/
    └── env.pagespeed.example                   # Optional PAGESPEED_API_KEY template
```
