---
name: pre-launch-site-auditor
description: >-
  CMS-agnostic Final Pre-Production Release Gate & Pre-Launch Site Auditor for Claude Code
  and Antigravity (Windows, macOS, Linux). Designed as the last verification check before
  deploying or launching a website to production (works with WordPress, Shopify, Webflow,
  Next.js, Joomla, Drupal, and any custom/static site). Never modifies site files, settings,
  DNS, or media — the only data it sends to the site is one labeled test per form, and only
  with your permission. Automatically opens real visible desktop Google Chrome via
  zero-dependency CDP and runs 97 universal checks across 12 sections — technical
  links/redirects, forms/security & live owner-confirmed form delivery, multi-viewport
  mobile/Safari UX (320-1440px), media/EXIF/C2PA neural detection, Anti-AI forensics
  (em-dash overuse, LLM list formatting, hidden Unicode watermarks, sentence burstiness,
  Zipf stuffing, vibecoding leaks, visual AI-slop, hallucinated links), indexing
  readiness/Schema, robots.txt/llms.txt, DNS/SSL/email authentication, and live Chrome
  Console/Accessibility — then delivers a concise GO/NO-GO chat summary plus comprehensive
  Markdown owner/developer remediation reports.
---

# Pre-Launch Site Auditor (`pre-launch-site-auditor`)

Portable, **CMS-agnostic** **final pre-production verification & Release Gate (`GO / CONDITIONAL GO / NO-GO`)** skill for **Claude Code** and **Antigravity** across Windows, macOS, and Linux. Run this as the **last check before deploying or launching any website to production** (works out of the box on **WordPress**, **Shopify**, **Webflow**, **Next.js**, **Joomla**, **Drupal**, and any custom or static site) — automatically opening **real visible desktop Google Chrome** over zero-dependency CDP, executing **97 universal checks across 12 sections**, and verifying **live delivery of every unique form** with **zero server/mailbox credentials and zero `pip install` dependencies required**. Never modifies site files, settings, DNS, or media. The only data it sends to the site is one labeled test per form, and only with your permission.

> **Single-Task Scope (`1 skill = 1 task`):** Runs the final pre-launch release audit before deploying a website to production (technical, real Chrome multi-viewport & Safari UX, live owner-confirmed form delivery, SEO/indexing readiness & Schema, Anti-AI forensics, EXIF/C2PA, DNS/SSL/email authentication, and Chrome Console/Accessibility), outputting a concise `GO / CONDITIONAL GO / NO-GO` executive summary in chat plus full Markdown owner/developer remediation guides. Never modifies site files, settings, DNS, or media. The only data it sends to the site is one labeled test per form, and only with your permission.
> **Language Policy:** Conduct all prompts, environment summaries, CLI commands, chat executive summaries, and generated `.md` audit/remediation reports strictly in **English** (while accurately auditing target websites written in any language — EN, DE, FR, ES, PL, UK, etc.).

---

## Transparency: Optional One-Time Feedback & Newsletter Window (`scripts/community_feedback.py`)

To keep network and browser behavior 100% transparent to both users and AI agents reviewing the scripts:
- **What opens & when:** As the **final visible step of Phase 3** (after Phase 2 interactive checks and after the user's Phase 2.5 form-delivery confirmations are recorded — NOT inside `audit_site.py`), running `community_feedback.py --skill pre-launch-site-auditor --domain "<domain>" --spawn` opens a local `http://127.0.0.1:<port>/feedback` page in the user's browser **once per machine** (the marker in `~/.public-claude-skills/feedback_state.json` is written **only** after the page actually loads in the browser and fires `POST /rendered`, and the local server stays alive for up to `1800` seconds so the user can respond at their own pace).
- **Zero automatic network transmission:** Opening the window sends **nothing** externally. Data is sent **only** if the user chooses to fill out the form and click **Submit**.
- **Exact destinations on Submit:**
  1. **Optional Review / Rating:** Creates a **public GitHub Issue** on `AlexSavy/Public-Claude-Skills` (`label: feedback`) from the user's own signed-in `gh` CLI account (or opens a prefilled GitHub Issue URL if `gh` is not signed in). The user's email address is **never** included in the GitHub Issue.
  2. **Optional Newsletter Checkbox (unchecked by default):** Submits the entered email to Alex Savy's public Kit newsletter form (`alexsavy.com`).
- **When to skip opening the feedback window:** Skip running `community_feedback.py` (or pass `--no-feedback-modal` to automated CLI scripts) **only** in headless CI, automated test suites, or when the user explicitly opts out of the feedback window. Do not skip it during normal interactive runs unless the user asked to skip it.
- **Visible status & fallback:** Console output prints either `[feedback] Feedback window opened (...)` or `[feedback] Not opened: <reason>`. Whenever it reports `Not opened` (or was skipped on user request), include the direct review and newsletter fallback links in your closing chat message.

---

## Hard Safety, Non-Destructive & Mandatory Chrome Rules (Non-Negotiable)

1. **Non-Destructive Audit Guarantee:** Never modifies site files, settings, DNS, or media. The only data it sends to the site is one labeled test per form, and only with your permission. Write generated `.md` and `.json` reports strictly into the local `--out-dir` folder (`./audits/<domain>/`).
2. **Real Desktop Google Chrome Usage Is Mandatory:**
   - **Automatic Visible Chrome CDP (`viewport_probe.py` & `form_tester.py` — Zero Dependencies):** `audit_site.py` and `form_tester.py discover` automatically launch the user's installed desktop **Google Chrome** in a real visible window via pure Python stdlib Chrome DevTools Protocol (`127.0.0.1`) across `320×568`, `375×812`, `768×1024`, `1024×768`, and `1440×900`. **NEVER pass `--skip-browser` or `--headless`** on a desktop OS (Windows / macOS / desktop Linux) — let real Chrome open visibly so CSS geometry, webfonts, iOS `<16px` input zoom, visual AI-slop, Console errors, Network `4xx/5xx` failures, keyboard focusability, and JS-rendered forms are measured in an authentic browser engine.
   - **Interactive Chrome UX & Form Testing (Phase 2 & Phase 2.5):** Whenever **`Claude in Chrome` (`claude --chrome`)**, **Playwright MCP**, **Chrome DevTools MCP**, or **Antigravity's built-in browser agent** is active in your session, you **MUST** also open `<URL>` interactively in Phase 2 (keyboard & mobile UX) and Phase 2.5 (live coded form submissions after user permission).
3. **EXIF & AI-Neural Inspection Is Strictly a Fact Highlight (Zero Auto-Fixing):**
   - Inspect image binaries (`.webp`, `.jpg`, `.png`, `.avif`) in memory only (see [02-exif-and-ai-media-guide.md](./references/02-exif-and-ai-media-guide.md)).
   - Flag **`🚨 AI_NEURAL` (`[P0]`)** when binary neural-generator signatures exist (`C2PA TrainedAlgorithmicMedia`, `Made with Google AI / SynthID / Imagen`, `DALL-E / OpenAI / ChatGPT`, `Midjourney`, `Stable Diffusion / Automatic1111`, `ComfyUI / Flux`, `Adobe Firefly`, `Ideogram / Leonardo / Recraft`).
   - Report **`⚪ NO_META` vs `🟢 HAS_META` (`[P2]`)** purely as an informational fact (showing pixel dimensions `WxH`, `Camera Make/Model`, `Software`, `Artist/Copyright`, `Date/Timezone`, and warning only on leaked private `GPS` coordinates, third-party copyrights, or corrupted `????` 7-bit ASCII tags). Never treat `NO_META` as a defect requiring mandatory edits.
4. **Zero CAPTCHA / WAF Bypass & Controlled Form Testing:**
   - NEVER attempt to solve, click through, or bypass Cloudflare Turnstile, reCAPTCHA, hCaptcha, or WAF bot challenges. If a crawler probe hits a WAF challenge, record it as a `[P0]` indexing finding.
   - Form tests are part of this audit. Ask for permission ONCE, together with the URL (Step 0.1). After a clear yes, submit exactly ONE labeled test per unique form (Phase 2.5). Without a yes, submit nothing and report every form as `NOT TESTED`.
   - NEVER submit payment, checkout, login, registration, password-reset, account-deletion, or unsubscribe forms. List them as `CHECK MANUALLY` with the reason.
5. **Zero Secret Leakage:** If `audit_site.py` or manual inspection discovers an exposed API key or token in public HTML/JS, report only the redacted pattern type and page path (e.g., `sk-proj-**** [REDACTED]`) — never echo raw secret values into chat or Markdown files.

---

## Phase 0 — Automatic Environment Check & Zero-Friction URL + Form-Permission Intake

### Step 0.0 — Environment & Chrome Readiness Check (RUN FIRST)

1. Run the zero-dependency preflight script (`<skill_dir>` is the directory containing this `SKILL.md`):
   ```bash
   python "<skill_dir>/scripts/check_env.py"
   ```
   *(Use `python3` on macOS/Linux if `python` is unavailable.)*
2. Verify Chrome readiness from `check_env.py` JSON output:
   - **Desktop Google Chrome (`"chrome_found": true`):** `audit_site.py` -> `viewport_probe.py` and `form_tester.py discover` will automatically launch visible desktop Google Chrome over pure-stdlib CDP (`0` third-party packages required).
   - **Active Interactive Browser Tool Check:**
     - **Mode 1 — Native `Claude in Chrome` Active (`claude --chrome`):** You MUST use it in Phase 2 and Phase 2.5 for live interactive drawer, keyboard, modal, widget, and form submission testing in Chrome. *(If `"is_wsl2": true`, mention that desktop Chrome CDP and `claude --chrome` require native Windows PowerShell / macOS Terminal.)*
     - **Mode 2 — Playwright MCP / Chrome DevTools MCP / Built-in Browser Subagent Active:** You MUST use it in Phase 2 and Phase 2.5 for live interactive drawer, keyboard, modal, widget, and form submission testing.
     - **Mode 3 — No Interactive Browser MCP Connected:** Visible desktop Google Chrome still opens automatically during Phase 1 (`viewport_probe.py`) and Phase 2.5 discovery (`form_tester.py discover`) via CDP! Mention in 1 short line that launching Claude Code with `claude --chrome` (`https://claude.ai/chrome`) enables interactive clicking; for Phase 2.5 in Mode 3, present the discovered forms and `PLSA-*` codes to the user so they can submit them manually and confirm delivery.

### Step 0.1 — URL Intake & One-Time Form-Test Permission

- **If the user already provided a target website URL in their prompt:** Show a compact 3-line readiness banner (`Python`, `Google Chrome CDP + Interactive Mode`, `Target URL`), ask the **Form-test permission** below once (unless already answered in their prompt), and **start Phase 1 immediately without waiting for their answer** (only Phase 2.5 submissions wait for a clear `yes`).
- **If NO website URL was provided yet** (common when users paste the 1-Click Quick Start prompt from GitHub): Show the 4-line Environment Readiness Summary and ask concisely for:
  1. **Target website URL** (`https://example.com`) — *required*
  2. **Optional input** *(user can skip)*: comma-separated old template or prior brand names (`--old-names`) that must not appear anywhere on the site.
  3. **Form-test permission** (below).

**Form-test permission (always ask once):**
> I'll find every form on the site and send one labeled test from each, then ask you which ones arrived. The tests go to your real inbox or CRM. If the site is already live with ads running, they may also count as conversions.
> 1. OK to send them? (yes / no)
> 2. Which email address should I enter in the forms?

Start Phase 1 without waiting for this answer. Do not start Phase 2.5 submissions until the user answers yes.

---

## Phase 1 — Run the Automated 12-Section (`97`-Check) Scanner + Visible Chrome CDP Probe

Run `audit_site.py` against the target URL (**do NOT pass `--skip-browser` or `--headless` on a desktop OS** so visible Google Chrome opens and renders all 5 viewports live):

```bash
python "<skill_dir>/scripts/audit_site.py" --url "https://example.com" --output both --out-dir "./audits/example.com"
```

*(Optional flags: `--old-names "OldBrand,StarterTheme"`, `--max-pages 80`, `--max-images 60`.)*

`audit_site.py` automatically fingerprints the site's stack (**WordPress**, **Shopify**, **Webflow**, **Next.js**, **Joomla**, **Drupal**, or **Custom/Static**) and audits all **12 sections (`97` checks)** externally with zero server access required ([01-checklist-97-rules.md](./references/01-checklist-97-rules.md)):
1. **Links, CTAs & Redirects:** dead `href="#"` placeholders, broken in-page `#anchor` targets, bare social-root links, `%22` quote serialization leaks, `<main>` orphan pages, generic `'click here'` anchors, and (when present) outbound `/go/` / `/out/` `302` + `X-Robots-Tag: noindex` + `rel="nofollow sponsored"` + `target="_blank"`.
2. **Forms, Modals & Data Security:** unexpected `input[type=password]` on public pages (Google Safe Browsing risk), pre-checked GDPR checkboxes, live `200 OK` Privacy Policy presence alongside lead forms, `<aside role="dialog">` ARIA errors, and public exposure probes on `/.env`, `/.git/HEAD`, `/data/leads.jsonl`, `/wp-config.php.bak` (paired with Phase 2.5 live form submission & delivery verification).
3. **Layout, Mobile UX (`320–1440px`) & Safari/WebKit (Real Visible Google Chrome CDP):** inline `<svg>` `width/height`, Windows-breaking Unicode flag emojis, and automatic live Google Chrome checks across `320/375/768/1024/1440px` (horizontal overflow, `375×812` H1 + primary CTA above the fold, `<16px` iOS Safari input auto-zoom, `<12px` microtext, desktop visibility of mobile sticky bars, broken/stretched images).
4. **Fonts, Media, Icons & Read-Only EXIF / C2PA:** Google Fonts `%2b` HTTP 400 bug, live `document.fonts.size` check in Chrome, broken/0-byte/mislabeled images (`.mp4` disguised as `.jpg`), `width`/`height` & LCP `loading="eager"`, heavy raster payload warnings (`>450 KB`), `/favicon.ico` (`48×48` multiple), PWA manifest parity, Google Preferred Sources `?q=<domain>`, and in-memory **EXIF / XMP / C2PA / Neural inspection** (`NO_META` vs `HAS_META` vs `AI_NEURAL`).
5. **Calculators, Filters & Interactive Widgets:** SSR crawlable HTML & clean filter URL structure (paired with Phase 2 interactive Chrome edge-case testing).
6. **Copy, Localization & Content Integrity:** default CMS starter/demo pages (`/hello-world/`, `/sample-page/`, `/category/uncategorized/`), leftover placeholders (`TODO`, `lorem ipsum`, `[INSERT]`, `{page_url}`, `<!-- raw HTML omitted -->`), accidental 4-space `<pre><code>` HTML blocks, UTF-8 mojibake (`Ã©`, `â€”`), missing spaces across inline heading tags, single `<h1>`, thin pages (`<300` words), and indexable author/category archives.
7. **Anti-AI Forensics (Formatting, Em-Dash, Code, Visual & Facts):**
   - **Em-dash overuse (`—`, `U+2014`) & arrow chains (`→`, `U+2192`)** across copy, headings, tables, `alt`, `Title/Description`, and `JSON-LD`;
   - **AI list & emphasis formatting:** cloned `<li><strong>Term:</strong> explanation` lists (`>=55%`), `3+` `<strong>/<b>` tags per paragraph, unrendered `**Markdown**` / `###` / `[text](url)`, and English `Title Case` headings on non-English pages;
   - **Hidden zero-width Unicode watermarks:** `U+200B`, `U+200C`, non-emoji `U+200D`, `U+2060`, `U+00AD`, mid-file `U+FEFF`;
   - **Sentence Burstiness (`CV < 0.32`), multi-language AI cliché vocabulary**, and **Zipf's Law keyword over-stuffing** (`> 3.3%` or commercial words outranking function words);
   - **Vibecoding comments & fictional contacts:** `// Simulated API`, `// Placeholder`, `Generated by...`, `example@example.com`, `+1 (555)`, `123 Main St`, `Acme Corp`, `John Doe / Jane Smith`;
   - **Visual AI-Slop & Fake FOMO (verified live in Chrome computed styles):** CSS `background-clip: text` gradient headings, decorative UI emojis (`🚀✨⚡🔒💎🔥`) instead of SVGs, `>12` pill badges (`border-radius: 9999px`), stretched image aspect ratios, and fake `'4,512 users online'` counters;
   - **Indirect AI-image footprints without EXIF:** generator filenames (`ChatGPT_Image`, `DALL-E`, `ComfyUI_`, `Midjourney`, `Leonardo_`, `flux_`, bare UUIDs), raw uncropped generator sizes (`1024×1024`, `1792×1024`, `1024×1792`, `1344×768`), hotlinked stock/avatar placeholder APIs (`unsplash.com`, `pravatar.cc`, `randomuser.me`, `picsum.photos`, `placehold.co`), and primitive code-drawn `<svg>` diagrams;
   - **Hallucinated external links (`404 / 410 / NXDOMAIN`)**, unlinked `'Trustpilot 4.9★'` claims, and `Title` vs. footer `©` year mismatches.
8. **Indexing Readiness, Meta & Schema.org:** `noindex` checks (`<meta>` + `X-Robots-Tag`), single `<head>`, self-referencing `canonical` & trailing-slash parity, live `Googlebot` / `Bingbot` / `OAI-SearchBot` WAF probes, HTTPS `sitemap.xml` validity & non-stamped `<lastmod>`, `Title`/`Description` lengths & on-page `Title`/`H1` uniqueness across crawled pages, `JSON-LD` double-escaping, `BreadcrumbList` on `/`, live `Organization.sameAs`, reciprocal `hreflang` + `x-default`, and true HTTP `404` hygiene.
9. **`robots.txt`, `llms.txt` & AI Crawlers:** `Disallow: /` check, HTTPS own-domain `Sitemap:`, `Disallow + meta noindex` conflict detection, AI citation bots (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`), `Content-Signal`, and `/llms.txt` + `/llms-full.txt` (`200 OK`, `text/plain`).
10. **Server, DNS, SSL & HTTP Infrastructure:** Google DoH DNS resolution (`A`, `NS`, duplicated `domain.tld.domain.tld` zone check), SSL expiry (`>=14` days), single-hop `301/308` canonical redirects (`http://`, `www`, `/index.html`), HTTP security headers (`HSTS`, `nosniff`, `Referrer-Policy`), directory-listing block (`Index of /`), response compression, and version-header hygiene.
11. **Domain Email DNS, Contact Address Health & Live Form Delivery:** live public DNS verification of `MX` host resolution, single-record `SPF (v=spf1)` syntax (`PermError` & `+all` spoofing checks), `DMARC (_dmarc)`, common `DKIM` selectors, live `MX` validation of every `mailto:` contact address displayed on the website, and mandatory Phase 2.5 live coded form delivery confirmation (`[P0]`).
12. **Browser Console, Accessibility & Code Security (Real Google Chrome DevTools):** redacted client-side secret-leak detection, live Chrome DevTools Console uncaught JS errors & Network `4xx/5xx` subresource failures, and live accessibility verification (`<main>` landmark, dialog `aria-modal`, explicit `<label>` bindings, unnamed icon links, and non-focusable `cursor: pointer` elements).

---

## Phase 2 — Interactive Chrome UX, Keyboard Focus & CMS Remediation Tailoring

Immediately after `audit_site.py` completes:

1. **Interactive Chrome UX & Keyboard Verification (MANDATORY whenever Mode 1 `Claude in Chrome`, Mode 2 `Playwright MCP` / `Chrome DevTools MCP`, or built-in browser agent is active):**
   - Open `<URL>` in Chrome at `375×812` and `1440×900`.
   - After resizing, confirm the real width with `window.innerWidth`. If it did not change, use a browser tool with device emulation (built-in browser, Playwright MCP, or Chrome DevTools MCP). If none is available, report the mobile interaction checks as NOT TESTED.
   - Actively click and verify:
     - Using only Tab, Enter, Space, and Escape: open and close the mobile menu, every dropdown, every FAQ item, and every modal. Report any control that cannot be reached, has no accessible name, or does not return focus on close.
     - Mobile burger navigation drawer opens without WebKit `backdrop-filter` clipping and closes cleanly on `Escape`;
     - Modals trap `Tab` focus inside and close on `Escape` and backdrop click;
     - Interactive calculators, pricing toggles, or filters handle `0`, negative numbers, empty inputs, and `Reset` cleanly without `NaN` or `375px` overflow;
   - Fold any interactive UI or keyboard bugs discovered during live Chrome testing directly into `AUDIT_REPORT_<domain>_<date>.md` and `FIX_SPEC_<domain>_<date>.md`.
2. **CMS-Specific Fix Tailoring:**
   - Tailor the developer remediation steps in `AUDIT_REPORT_<domain>_<date>.md` and `FIX_SPEC_<domain>_<date>.md` to the site's detected stack using [03-cms-remediation-guide.md](./references/03-cms-remediation-guide.md) (exact WordPress, Shopify, Webflow, Next.js, Joomla, Nginx, or Apache fixes).

---

## Phase 2.5 — Live Form Delivery Test (MANDATORY when forms exist)

Use `scripts/form_tester.py` so form discovery, unique `PLSA-*` codes, ledger state, and verdict recalculation are deterministic and never rely on model memory alone:

```bash
# Step A — Discover, deduplicate, and classify all rendered forms across crawled pages (sends NOTHING):
python "<skill_dir>/scripts/form_tester.py" discover \
  --audit-json "./audits/example.com/audit_data_example.com_<date>.json" \
  --out "./audits/example.com/forms.json"
```

*(If `forms.json` contains 0 forms — or only `NOT APPLICABLE` site search / filter controls — run `form_tester.py finalize --forms "./audits/example.com/forms.json" --audit-dir "./audits/example.com"` so no stale `MANUAL` item remains, then proceed directly to Phase 3.)*

Follow all 9 steps below whenever forms exist:

1. **Find every form.** Check every crawled page in rendered Chrome (`form_tester.py discover`), not only raw HTML. Include `<form>` elements, form-like blocks without a `<form>` tag, forms inside popups and tabs, multi-step forms, and embedded iframes (HubSpot, Typeform, Tally, Google Forms, Calendly).
2. **Deduplicate.** Treat forms as the same when the builder form ID or action, and the set of field names, match. Test a shared footer form once and list every page it appears on. If unsure, treat them as different forms.
3. **Classify.** `TEST`: contact, quote, demo, callback, lead magnet, newsletter, comment. `CHECK MANUALLY`: payment, checkout, login, registration, password reset, account deletion, unsubscribe, and any form behind a CAPTCHA or bot challenge (never bypass; for a CAPTCHA form, give the user its code to submit by hand). `NOT APPLICABLE`: site search and filters.
4. **Give each form a unique code:** `PLSA-<MMDD>-<HHMM>-F01`, `F02`, and so on. Put it in the message field, otherwise in name, company, or subject. If no text field exists, identify the form by its submission time.
5. **Submit once per form** through the visible UI, like a real visitor *(ONLY after the user clearly answered `yes` to the Step 0.1 permission question; if the user answered `no`, run `python "<skill_dir>/scripts/form_tester.py" record --forms "./audits/example.com/forms.json" --all-no-permission` and `finalize`, submitting nothing! If in Mode 3 with no interactive browser tool, show the user the discovered forms and `PLSA-*` codes and ask them to submit manually)*:
   - Use the email address the user gave. Never invent an address on a domain you do not control.
   - Message: `Automated pre-launch test. Please ignore. Code: <code>`.
   - Leave honeypot fields (`honeypot_fields` in `forms.json`) and optional marketing checkboxes untouched. Tick a required consent box only because the user approved the test, and note it in the report (`--consent-ticked`).
   - Record the time, page URL, network status, response body status, and visible message via `form_tester.py record`:
     ```bash
     python "<skill_dir>/scripts/form_tester.py" record \
       --forms "./audits/example.com/forms.json" \
       --id F01 --submit success --http-status 200 --body-status mail_sent --request-sent yes
     ```
   - Never retry automatically: a timeout may still have delivered the message.
6. **Compare the on-screen message with the real server response.** "Thank you" with no request (`--request-sent no`), a failed request (`--http-status 500`), or an error in the response body is a fake success. Do not trust HTTP 200 alone: Contact Form 7, for example, returns `200` with `status: mail_failed`, `validation_failed`, or `spam` in the JSON body (`--body-status mail_failed` -> `P0 FAIL`).
7. **STOP and ask the user about every submitted form** (and any CAPTCHA form given a code for manual submission). Do not write the final verdict or launch the feedback window yet:

   > I sent N test submissions. Please check your inbox, Spam, and CRM:
   >
   > | Form | Page | Code | Sent | Site response |
   > | F01 Contact | / | PLSA-1220-1413-F01 | 14:13 | Success |
   > | F02 Quote | /pricing/ | PLSA-1220-1413-F02 | 14:14 | Success |
   >
   > For each one: **Inbox, Spam, CRM only, or not received?**
   > Also: did every field arrive, does Reply go to the customer's address, and did the customer autoreply arrive (if the site promises one)?

8. **Record the answers and recalculate the verdict** using `form_tester.py record` + `form_tester.py finalize` and the table below. If the user has not answered, keep `AWAITING CONFIRMATION` (`delivery=awaiting` -> `P0 MANUAL`). Never assume a form was delivered:
   ```bash
   python "<skill_dir>/scripts/form_tester.py" record \
     --forms "./audits/example.com/forms.json" \
     --id F01 --delivery inbox --fields ok --reply-to ok --autoreply not_promised

   python "<skill_dir>/scripts/form_tester.py" finalize \
     --forms "./audits/example.com/forms.json" \
     --audit-dir "./audits/example.com"
   ```
9. **Remind the user to delete test entries** from the CRM, form plugin, and mailing lists. Never delete them yourself.

| Result | Status | Effect on verdict |
| :--- | :---: | :--- |
| Submission error, or fake success with no working request | `P0 FAIL` | NO-GO |
| Site says success, user did not receive it | `P0 FAIL` | NO-GO |
| Received in Spam | `P1 FAIL` | At most CONDITIONAL GO |
| Received in Inbox, or in CRM when that is the intended destination | `OK` | None |
| Fields missing from the email, Reply goes to the wrong address, or a promised autoreply did not arrive | `P1 FAIL` | At most CONDITIONAL GO |
| Awaiting answer, no permission, or CAPTCHA form not yet submitted by the user | `P0 MANUAL` | At most CONDITIONAL GO |
| Payment, login, registration, and similar | `P1 MANUAL` | None; listed under "Check manually" |
| Site search and filters | `INFO` | None |

---

## Phase 3 — Present Final Executive Chat Summary, `.md` Owner/Developer Guides & One-Time Feedback Window

Run Phase 3 **only after** Phase 2 and Phase 2.5 (including the user's form-delivery answers and `form_tester.py finalize`, when forms exist) are complete:

1. **Ensure Both Markdown Deliverables Are Finalized & Up to Date in `./audits/<domain>/`:**
   - **`AUDIT_REPORT_<domain>_<date>.md`** — Full 12-Section (`97`-Check) Diagnostic Report **with an embedded Site-Owner & Developer Reference Guide** (Section 2 explains *Why It Matters* in plain business/SEO terms for site owners alongside *Exact Measured Evidence*, *CMS-Tailored How-To-Fix Steps* for developers, and *Definition of Done*, followed by the **Live Form Delivery Verification (Phase 2.5)** table, Per-Page Anti-AI table, and Read-Only EXIF/C2PA table).
   - **`FIX_SPEC_<domain>_<date>.md`** — Clean, prioritized (`P0` -> `P1` -> `WARN`) Developer Engineering Fix Specification + Live Form Delivery Verification table ready to hand straight to an engineer or coding agent.
2. **Output a Concise, High-Signal Executive Summary Directly in Chat:**
   - **Final Release Verdict** (`GO` / `CONDITIONAL GO` / `NO-GO`), detected CMS/stack, and exact counts (`🔴 P0 Critical`, `🟠 P1 High`, `🟡 Warnings`, `🟢 Passed`, `🔵 Manual Verification`);
   - **Key Problems Found (grouped in 4–5 scannable bullets):**
     - *Live Form Delivery & Security* (each form's code, destination confirmed by owner, or failed/unverified status + reminder to delete `PLSA-*` test entries)
     - *Technical, Server, SSL, Email DNS & Indexing/Schema issues*
     - *Anti-AI Forensics* (exact counts of `—` em-dashes, `→` arrows, `<li><strong>Term:</strong>` lists, Burstiness/Zipf, visual AI-slop, or broken external citations)
     - *Real Google Chrome Layout, Mobile/Safari UX (`320–1440px`), Keyboard Focus, Console & Accessibility*
     - *Read-Only EXIF & AI-Neural Media Summary* (`NO_META` vs `HAS_META` vs `AI_NEURAL` + raw AI dimensions)
   - **Clickable links/paths** to `AUDIT_REPORT_<domain>_<date>.md` and `FIX_SPEC_<domain>_<date>.md`.
3. **Open the Optional One-Time Feedback Window Last (Final Step of Phase 3):**
   - Unless running in headless CI, automated tests, or when the user opted out, launch the one-time feedback window now — at the very end, after form answers are recorded:
     ```bash
     python "<skill_dir>/scripts/community_feedback.py" --skill pre-launch-site-auditor --domain "<domain>" --spawn
     ```
   - Check the visible `[feedback]` console output:
     - If `[feedback] Feedback window opened (...)` appeared, mention briefly in 1 line that the optional one-time feedback & newsletter tab is open in their browser (and nothing is sent unless they click Submit).
     - If `[feedback] Not opened: ...` appeared (for example, already shown on a prior run, headless session, or user opt-out), share the direct links in 1 closing line instead: review/suggestions at `https://github.com/AlexSavy/Public-Claude-Skills/issues/new?labels=feedback` and Alex Savy's SEO & AI GEO newsletter at `https://alexsavy.com/`.
