# Pre-Launch Site Auditor (`pre-launch-site-auditor`)

Single-task, **CMS-agnostic** **final pre-production Release Gate (`GO / CONDITIONAL GO / NO-GO`)** skill for **Claude Code** and **Antigravity** (Windows / macOS / Linux). Run it as your **last check before deploying or launching any website to production** — automatically opening **real visible desktop Google Chrome via zero-dependency CDP**, executing **12 sections and 97 universal checks**, testing **every unique form with an owner-confirmed coded submission**, and delivering a scannable executive summary in chat plus comprehensive Markdown reports with **plain-English business/SEO explanations for site owners** and **CMS-tailored fix instructions for developers**. Never modifies site files, settings, DNS, or media. The only data it sends to the site is one labeled test per form, and only with your permission:

- **Real Visible Desktop Google Chrome Inspection (`scripts/viewport_probe.py` — Zero `pip`/`npm` Dependencies):** Automatically launches your installed desktop **Google Chrome** in a visible window over pure Python stdlib Chrome DevTools Protocol (`127.0.0.1`) across `320×568`, `375×812`, `768×1024`, `1024×768`, and `1440×900` — plus pairs seamlessly with **`Claude in Chrome` (`claude --chrome`)** or **Playwright MCP** for interactive mobile-menu, keyboard (`Tab`/`Enter`/`Space`/`Escape`), modal, calculator, and live form testing.
- **Universal Live Form Discovery & Delivery Confirmation (`scripts/form_tester.py` — Phase 2.5):** Discovers every `<form>`, JS form block, popup/modal form, multi-step form, and embedded form iframe (HubSpot, Typeform, Tally, Google Forms, Calendly) in rendered Chrome; deduplicates shared header/footer forms across pages; skips honeypot traps; marks payment/login/registration/CAPTCHA forms for safe manual review; asks your permission once, submits one uniquely coded (`PLSA-<MMDD>-<HHMM>-Fxx`) test per form, catches fake UI `"Thank you"` states (including HTTP `200` with `mail_failed`), and confirms with you where every single submission arrived (`Inbox`, `Spam`, `CRM`, or `Not received`).
- **12-Section (`97`-Check) Scanner (`scripts/audit_site.py` — Pure Python 3.10+ Stdlib):**
  1. **Links, CTAs & Outbound Redirects:** Dead `href="#"` anchors, broken in-page `#anchor` targets, bare social-root links, `%22` quote leaks, `<main>` orphan pages, generic `'click here'` anchors, and `/go/` or `/out/` `302` + `X-Robots-Tag: noindex` + `rel="nofollow sponsored"` checks.
  2. **Forms, Modals & Data Security:** Real backend submission & delivery verification (Phase 2.5), unexpected `input[type=password]` phishing-flag risks, pre-checked GDPR checkboxes, live `200 OK` Privacy Policy presence alongside forms, `<aside role="dialog">` ARIA bugs, and public exposure probes (`/.env`, `/.git/HEAD`, `/data/leads.jsonl`, `/wp-config.php.bak`).
  3. **Layout, Mobile UX (`320–1440px`) & iOS Safari/WebKit (Live in Chrome):** Horizontal overflow across `320/375/768/1024/1440px`, `375×812` H1 + primary CTA above the fold, `<16px` input auto-zoom traps in iOS Safari, WebKit `backdrop-filter` mobile-drawer clipping, inline `<svg>` `width/height`, and Windows-breaking Unicode flag emojis.
  4. **Fonts, Media, Icons & Read-Only EXIF / C2PA Forensics:** Google Fonts `%2b` HTTP 400 errors, live `document.fonts.size` verification in Chrome, `.mp4` files disguised as `.jpg`, LCP `fetchpriority="high"`, heavy raster image warnings (`>450 KB`), `/favicon.ico` (`48×48` multiple), PWA manifest parity, and **non-destructive in-memory binary EXIF / XMP / C2PA / Neural inspection** (`NO_META` vs `HAS_META` vs `AI_NEURAL` + private `GPS` leak alerts).
  5. **Calculators, Filters & Interactive Widgets:** SSR crawlable HTML, clean non-bloated filter URLs, and interactive boundary edge-case testing (`0`, negative, empty, `Reset`).
  6. **Copy, Localization & Content Integrity:** Default CMS starter/demo pages (`/hello-world/`, `/sample-page/`, `/category/uncategorized/`), leftover placeholders (`TODO`, `lorem ipsum`, `[INSERT]`, `{page_url}`, `<!-- raw HTML omitted -->`), accidental 4-space `<pre><code>` HTML blocks, UTF-8 mojibake, missing spaces across inline heading tags, single `H1`, thin-page detection (`<300` words), and indexable author/category archives.
  7. **Anti-AI Forensics (10 Dedicated Checks):**
     - **Em-dash overuse (`—`, `U+2014`) & formulaic arrow chains (`→`, `U+2192`)** across prose, headings, tables, `alt`, `Title/Description`, and `JSON-LD`;
     - **LLM Formatting Tells:** cloned `<li><strong>Term:</strong> explanation` lists, `3+` `<strong>` tags in a single paragraph, unrendered `**Markdown**` / `###` / `[text](url)`, and English `Title Case` headings on non-English pages;
     - **Hidden Zero-Width LLM Unicode Watermarks:** `U+200B`, `U+200C`, non-emoji `U+200D`, `U+2060`, `U+00AD`, mid-file `U+FEFF`;
     - **Sentence Burstiness (`CV < 0.32`), Stock AI Clichés** (EN/DE/FR/PL/UK), and **Zipf's Law Keyword Over-Stuffing (`> 3.3%`)**;
     - **Vibecoding Leaks & Fictional Contacts:** `// Simulated API`, `// Placeholder`, `example@example.com`, `+1 (555)`, `123 Main St`, `Acme Corp`, `John Doe / Jane Smith`;
     - **Visual 'AI-Slop' & Fake FOMO (Live Chrome Computed Styles):** CSS `background-clip: text` gradient headings, decorative UI emojis (`🚀✨⚡🔒💎🔥`) instead of SVGs, `>12` pill badges (`border-radius: 9999px`), stretched aspect ratios, and fake `'4,512 users online'` counters;
     - **Indirect AI-Image Footprints (Even Without EXIF):** `ChatGPT_Image` / `DALL-E` / `ComfyUI_` / UUID filenames, raw uncropped generator canvases (`1024×1024`, `1792×1024`, `1344×768`), hotlinked `unsplash.com` / `pravatar.cc` / `picsum.photos` placeholders, and primitive code-drawn `<svg>` diagrams;
     - **Hallucinated External Citations (`404 / NXDOMAIN`)**, unlinked `'Trustpilot 4.9★'` claims, and `Title` vs. footer `©` year mismatches.
  8. **Indexing Readiness, Meta & Schema.org (`JSON-LD`):** Production `noindex` leaks, single `<head>`, self-referencing `canonical`, live `Googlebot` / `Bingbot` / `OAI-SearchBot` WAF challenge probes, HTTPS `sitemap.xml` `<lastmod>` authenticity, on-page `Title`/`H1` uniqueness across crawled URLs, `JSON-LD` double-escaping, live `Organization.sameAs`, reciprocal `hreflang`, and true HTTP `404` templates.
  9. **`robots.txt`, `llms.txt` & AI Crawlers:** `Disallow + meta noindex` conflict detection, explicit AI search bot rules (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`), `Content-Signal`, and `/llms.txt` + `/llms-full.txt` (`200 OK`, `text/plain`).
  10. **Server, DNS, SSL & HTTP Infrastructure:** Cross-platform Google DoH DNS checks (`A`, `NS`, duplicated `domain.tld.domain.tld` zone bug), SSL expiry, single-hop `301/308` redirects (`http://`, `www`, `/index.html`), HTTP security headers (`HSTS`, `nosniff`, `Referrer-Policy`), directory-listing protection (`Index of /`), and Gzip/Brotli compression.
  11. **Domain Email DNS, Contact Address Health & Live Form Delivery (Zero Credentials Needed):** Live external DNS verification of `MX` host resolution, single-record `SPF` (`PermError` & `+all` checks), `DKIM` (common selectors), `DMARC`, live `MX` verification for every `mailto:` address published on the site, and Phase 2.5 owner-confirmed live coded form delivery (`[P0]`).
  12. **Browser Console, Accessibility & Code Security (Live in Chrome DevTools):** Redacted client-side secret-leak scanning, live Chrome DevTools Console uncaught JS errors & Network `4xx/5xx` failures, and `<main>` landmark / keyboard focusability (`cursor: pointer` non-focusable elements) / dialog ARIA / form `<label>` accessibility checks.
- **Two Structured `.md` Deliverables + Chat Summary on Every Run:**
  1. **Executive Chat Summary** highlighting the Release Verdict (`GO / CONDITIONAL GO / NO-GO`), `P0/P1/WARN/MANUAL` counts, and key findings by category;
  2. **`AUDIT_REPORT_<domain>_<date>.md`** — Complete 12-section (`97`-check) diagnostic report containing an embedded **Site-Owner & Developer Reference Guide** (*Why It Matters* + *Measured Evidence* + *CMS-Agnostic How-To-Fix* + *Definition of Done*), Live Form Delivery Verification table, Per-Page Anti-AI table, and Read-Only EXIF/C2PA table;
  3. **`FIX_SPEC_<domain>_<date>.md`** — Clean prioritized (`P0` -> `P1` -> `WARN`) engineering ticket specification + Live Form Delivery Verification table ready to hand directly to a developer or coding agent.
- **One-Time Community Review & SEO Newsletter Window (`scripts/community_feedback.py`):** Opened as the **final step of Phase 3** (after form delivery confirmations are recorded), launching a local `127.0.0.1` browser tab **once per machine** (marked in `~/.public-claude-skills/feedback_state.json` only after `/rendered` loads, with an `1800`-second local server window). Nothing is sent unless you click **Submit**: leaving a review creates a public GitHub Issue on `AlexSavy/Public-Claude-Skills` (`label: feedback`) from your signed-in GitHub account (your email is never included on GitHub), and checking the newsletter box subscribes your email to Alex Savy's practical SEO & AI GEO newsletter (`https://alexsavy.com/`).

> **Single-Task Scope (`1 skill = 1 task`):** Final pre-launch / pre-production Release Gate before going live (technical, real Chrome multi-viewport & Safari UX, owner-confirmed live form delivery, Anti-AI forensics, SEO/Schema readiness, EXIF/C2PA, DNS/SSL/email authentication, and Chrome Console/Accessibility). Never modifies site files, settings, DNS, or media. The only data it sends to the site is one labeled test per form, and only with your permission.
>
> **CMS Compatibility:** Auto-detects and supports **WordPress** (Yoast / Rank Math), **Shopify**, **Webflow**, **Next.js / React**, **Joomla**, **Drupal**, and any custom/static web stack — requiring only a public URL (zero server or mailbox access needed).
>
> **Language Policy:** All skill files, prompts, CLI commands, chat summaries, and generated `.md` reports are strictly in **English** (while auditing target websites in any language).

---

## Quick Start (Copy & Paste Directly into Claude Code)

Paste either prompt below directly into **Claude Code** (`claude --chrome` in your terminal or the VS Code Claude Code extension):

### Option A — 1-Prompt Install + Launch (Fresh Machine, Zero Placeholders to Edit)
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills into a short path (such as ~/Public-Claude-Skills with git -c core.longpaths=true on Windows) if not already cloned, copy the pre-launch-site-auditor folder into my local ~/.claude/skills/pre-launch-site-auditor directory, and run the pre-launch-site-auditor workflow. Start with the environment check, then ask me for the staging or production website URL I want to verify in Google Chrome before going live. Find every form on the site, ask my permission once, send one uniquely coded test from each form, then ask me whether each one arrived. After the audit, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

### Option B — Direct Pre-Launch Audit When Already Installed
```text
Run the pre-launch-site-auditor skill on https://example.com. Execute the full 12-section (97-check) pre-production check with visible Google Chrome inspection, give me a concise GO/NO-GO executive summary of all issues found in chat, and generate the full Markdown audit report (with site-owner explanations and developer fix guide) plus the prioritized engineering fix specification. Find every form on the site, ask my permission once, send one uniquely coded test from each form, then ask me whether each one arrived. After the audit, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

---

## Manual CLI Installation

### Claude Code (CLI / VS Code)
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\pre-launch-site-auditor" "$env:USERPROFILE\.claude\skills\pre-launch-site-auditor"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  mkdir -p ~/.claude/skills
  cp -R Public-Claude-Skills/pre-launch-site-auditor ~/.claude/skills/
  ```

**How Google Chrome Is Used:**
- **Automatic Zero-Dependency Chrome CDP (Built-In):** As long as desktop **Google Chrome** is installed, `viewport_probe.py` and `form_tester.py discover` automatically open a visible Chrome window over CDP across `320px–1440px` with zero `pip` or `npm` packages required!
- **Interactive Clicking (`Claude in Chrome` or `Playwright MCP`):** To let Claude also click mobile burger drawers, modals, keyboard focus flows, calculators, and submit coded test forms interactively in Phases 2 & 2.5, launch Claude Code with `claude --chrome` (`https://claude.ai/chrome`) or add Playwright MCP (`claude mcp add playwright -- npx @playwright/mcp@latest`).

### Antigravity
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.gemini\config\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\pre-launch-site-auditor" "$env:USERPROFILE\.gemini\config\skills\pre-launch-site-auditor"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  cp -R Public-Claude-Skills/pre-launch-site-auditor ~/.gemini/config/skills/
  ```

---

## Standalone CLI Usage (Direct Python Execution)

You can also invoke the zero-dependency scanner, visible Google Chrome CDP probe, and form ledger directly from any terminal:

```bash
python ~/.claude/skills/pre-launch-site-auditor/scripts/audit_site.py \
  --url "https://example.com" \
  --output both \
  --out-dir "./audits/example.com"

python ~/.claude/skills/pre-launch-site-auditor/scripts/form_tester.py discover \
  --audit-json "./audits/example.com/audit_data_example.com_<date>.json" \
  --out "./audits/example.com/forms.json"
```

Optional `audit_site.py` flags:
- `--old-names "StarterTheme,OldBrand"` — Flag any leftover occurrences of legacy template or brand names.
- `--max-pages 100` / `--max-images 80` — Adjust sitemap crawl and binary EXIF inspection limits.
- `--headless` — Run the Google Chrome CDP probe headlessly (for CI/Linux servers without a display; default opens visible desktop Google Chrome).

---

## Directory Structure

```text
pre-launch-site-auditor/
├── README.md                                   # Standalone install, Quick Start & CLI guide
├── SKILL.md                                    # Main cross-platform Phase 0–3 Pre-Launch Release Gate runbook
├── references/
│   ├── 01-checklist-97-rules.md                # All 97 pre-launch checks across 12 universal sections
│   ├── 02-exif-and-ai-media-guide.md           # Read-Only EXIF (NO_META/HAS_META), C2PA & AI-image forensics
│   └── 03-cms-remediation-guide.md             # WordPress, Shopify, Webflow, Next.js, Joomla & Nginx/Apache fixes
└── scripts/
    ├── check_env.py                            # OS, WSL2, Python, Chrome & browser-driver preflight check
    ├── audit_site.py                           # Zero-dependency 12-section scanner & .md generator
    ├── viewport_probe.py                       # Zero-dependency visible Google Chrome CDP probe (320–1440px, Console, Keyboard A11y)
    ├── form_tester.py                          # Phase 2.5 rendered-Chrome form discovery, coded ledger & verdict finalizer
    ├── launch_chrome_cdp.ps1                   # Persistent visible Google Chrome CDP launcher (Windows)
    ├── launch_chrome_cdp.sh                    # Persistent visible Google Chrome CDP launcher (macOS / Linux)
    └── community_feedback.py                   # Strictly one-time GitHub review & Alex Savy newsletter modal (Phase 3 end)
```
