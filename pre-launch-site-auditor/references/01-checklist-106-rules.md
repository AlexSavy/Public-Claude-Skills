# Pre-Launch Website Audit & Anti-AI Checklist (106 Checks Across 13 Sections)

> Complete final pre-production reference catalog for `pre-launch-site-auditor`. Every rule is **CMS-agnostic** (applies across **WordPress**, **Shopify**, **Webflow**, **Next.js**, **Joomla**, **Drupal**, and custom static/dynamic stacks) and runs externally in **100% Read-Only Mode** without requiring server or mailbox credentials.

---

## 1. Links, CTAs & Redirects (7 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `01` | **[P0]** | **All CTA buttons & navigation links resolve** | Every button and link (header, hero, sticky bar, cards, tables, banners, inline prose) leads to a valid live destination — zero `404` responses, zero dead `href="#"` placeholders, and zero accidental redirects back to `'/'`. |
| `02` | **[P0]** | **Zero escaped `%22` quotes inside URLs** | No links or redirect targets contain escaped quote artifacts (`%22`, `'"https://..."'`) caused by double string/JSON serialization in templates or scripts. |
| `03` | **[P0]** | **CTA label & destination parity** | The action, product, or offer promised on a button (or card heading directly above it) matches the destination page the user actually lands on. |
| `04` | **[P1]** | **Outbound cloaked / tracking redirects (`/go/`, `/out/`)** | If the site uses outbound tracking/affiliate slugs (`/go/*`, `/out/*`, `/recommends/*`), they use server-side `302/307` redirects (not client-side JS), emit `X-Robots-Tag: noindex, nofollow` + `Cache-Control: no-store`, and do not expose a public `200 OK` directory listing. |
| `05` | **[P1]** | **Graceful fallback for retired redirect slugs** | Visiting an expired or mistyped outbound tracking slug routes to a relevant category/fallback offer rather than silently looping back to the same page. |
| `06` | **[P1]** | **`rel` and `target` attributes on external links** | Commercial/sponsored links declare `rel="nofollow sponsored noopener"` and `target="_blank"`; editorial citations to primary sources/authorities use `target="_blank" rel="noopener"` without `sponsored`. |
| `07` | **[P1]** | **Zero broken internal links or `<main>` orphan pages** | Internal links across menus, body copy, breadcrumbs, and footers resolve directly with `200 OK` (zero redirect chains or `404`s); every core content page receives contextual in-body (`<main>`) links without generic `'click here'` anchors. |

---

## 2. Forms, Modals & Data Security (7 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `08` | **[P0]** | **Real backend submission for every form** | Form endpoints return real `2xx` responses and deliver submissions; the UI never displays a fake `'Sent successfully'` toast when the network request fails (`4xx/5xx`) or no backend handler exists. |
| `09` | **[P0]** | **Zero unexpected password fields on public pages** | Non-authenticated marketing, editorial, or lead pages contain zero `input[type=password]` fields or third-party brand login clones (protects against Google Safe Browsing phishing flags). |
| `10` | **[P0]** | **Zero non-functional / dummy interactive controls** | No decorative buttons (`'Subscribe'`, `'Report'`, `'Verify'`, `'Apply'`) trigger fake client-side toasts without executing real logic. |
| `11` | **[P0]** | **Sensitive server paths & lead storage blocked (`403/404`)** | Stored form leads, backups, and config files (`/.env`, `/.git/HEAD`, `/data/*`, `*.jsonl`, `*.csv`, `*.sql`, `wp-config.php.bak`) are inaccessible from the public web (`403/404`) and preserved across deployments. |
| `12` | **[P1]** | **Unchecked consent boxes & zero client-side ESP keys** | GDPR/privacy consent checkboxes default to unchecked (`checked == 0`), are required before submission, and never expose private ESP/SMTP API keys in client-side JS. |
| `13` | **[P1]** | **Field validation & baseline anti-spam protection** | Inputs declare proper `name`, `type`, and `<label>` bindings, enforce both client- and server-side validation, and include honeypot/rate-limit protection. |
| `14` | **[P1]** | **Modal keyboard accessibility & ARIA semantics** | Modals move focus into the dialog on open, trap `Tab` focus inside, close on `Escape` and backdrop click, and use `<div role="dialog" aria-modal="true">` or `<dialog>` (never `<aside role="dialog">`). |

---

## 3. Layout, Mobile UX & Safari/WebKit (14 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `15` | **[P0]** | **Zero horizontal scroll overflow (`320–1440px`)** | `document.documentElement.scrollWidth == innerWidth` across `320`, `375`, `768`, `1024`, and `1440px`; CSS Grid children use `minmax(0, 1fr)` so wide tables or long tokens never stretch mobile viewports. |
| `16` | **[P0]** | **Mobile above-the-fold clarity (`375×812`)** | `H1`, core value proposition, and primary CTA button are visible on `375×812` without scrolling; header logo never collides with navigation or CTA buttons. |
| `17` | **[P0]** | **Mobile drawer menu & WebKit `backdrop-filter` safety** | Mobile navigation opens cleanly in iOS Safari (drawer placed outside any `<header>` using `backdrop-filter: blur()`, which otherwise clips fixed children in WebKit), closes on `Escape`, and resets `aria-expanded="false"`. |
| `18` | **[P1]** | **Zero double vertical scrollbars** | `<main>` avoids `overflow-x: hidden` (which creates a nested vertical scrollbar); horizontal overflow clipping uses `overflow-x: clip` on `html, body`. |
| `19` | **[P1]** | **Mobile sticky bottom bar behavior** | Mobile sticky bars are hidden on desktop (`>=768px`), appear after scrolling past the hero on mobile, and apply `env(safe-area-inset-bottom)` padding so footer links are never covered. |
| `20` | **[P1]** | **Anchor scroll offset under sticky headers** | `scroll-padding-top` on `html` (or `scroll-margin-top` on headings) prevents TOC/anchor jumps from hiding `H2/H3` headings underneath a fixed header. |
| `21` | **[P1]** | **Non-intrusive floating widgets on mobile** | Floating chat/support launchers stay compact (`44–48px`) on mobile and never obscure primary CTAs, cookie controls, or form submit buttons. |
| `22` | **[P1]** | **Tap targets (`>=44px`), font sizes (`>=12px`) & contrast** | Interactive controls have `>=44×44px` hit areas, body copy uses `16–17px` (`<=68ch` line length) with zero `<12px` microtext, and WCAG AA contrast (`>=4.5:1`) holds on text and CTAs. |
| `23` | **[P1]** | **Responsive data tables & reasonable page height** | Wide tables adapt into stacked cards or scrollable containers with visual scroll cues (never silently clipping columns), and mobile page height is not bloated by duplicated sections (`<18,000px`). |
| `24` | **[P1]** | **iOS Safari input auto-zoom prevention (`>=16px`)** | All `<input>`, `<select>`, and `<textarea>` controls use `font-size >= 16px` on mobile (preventing forced iOS Safari viewport zoom on focus) and appropriate `inputmode` attributes. |
| `25` | **[P1]** | **Explicit inline `<svg>` dimensions & vector flags** | Every inline `<svg>` sets `width`, `height`, and `viewBox` (preventing giant unstyled SVG flashes); locale switchers use SVG flags rather than Unicode flag emojis (which render as two-letter codes on Windows). |
| `26` | **[P1]** | **Safe fonts & transforms inside external `.svg` files** | External `<img src="*.svg">` graphics rely on system fonts or outlined paths (browsers block external webfonts inside `<img>`-embedded SVGs) and `transform-box: fill-box` for animations. |
| `27` | **[P1]** | **DOM tree integrity & CSS isolation** | Zero unclosed `</div>` / `</section>` tags, class-name collisions across components, or `@media print` rules leaking into screen layouts. |
| `28` | **[P2]** | **GPU-safe animations & graceful no-JS visibility** | Motion animates only `transform` and `opacity`, honors `prefers-reduced-motion`, and never leaves primary content permanently invisible (`opacity: 0`) if JS fails to run. |

---

## 4. Fonts, Media, Icons & Read-Only EXIF (9 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `29` | **[P0]** | **Webfont loading & zero `%2b` Google Fonts 400 errors** | `document.fonts.size > 0` and font requests return `200 OK` (no `+` characters double-encoded as `%2b` in Google Fonts URLs), with full character-subset support (`latin-ext`, `cyrillic`, etc.). |
| `30` | **[P0]** | **Zero broken, 0-byte, or mislabeled image files** | All `<img>` assets load (`naturalWidth > 0`), contain >0 bytes, match their file extension magic bytes (no `.mp4` disguised as `.jpg` or HTML soft-200 error pages), and carry no unintended watermarks. |
| `31` | **[P1]** | **Explicit `width`/`height`, WebP/AVIF & LCP priority** | Every `<img>` declares `width` and `height` (preventing CLS); the above-the-fold LCP image uses `fetchpriority="high"` without `loading="lazy"`, while below-the-fold images use `loading="lazy"`. |
| `32` | **[P1]** | **Screenshot hygiene, redaction & zero duplicate media** | Product screenshots crop unnecessary browser chrome, redact sensitive data with solid opaque fills (never reversible blur/pixelation), avoid repeating identical images across sections, and have descriptive `alt` text. |
| `33` | **[P0]** | **Read-Only AI / Neural metadata detection in images** | In-memory binary scan of `.webp`, `.jpg`, `.png`, and `.avif` files (never modifying files) flagging neural generator signatures in `C2PA / JUMBF` (`TrainedAlgorithmicMedia`, `c2pa.actions`), `XMP`, PNG `tEXt/iTXt` prompt chunks, and EXIF `Software` (`Midjourney`, `DALL-E / OpenAI / ChatGPT`, `Made with Google AI / Imagen / SynthID`, `Stable Diffusion / Automatic1111`, `ComfyUI / Flux`, `Adobe Firefly`, `Ideogram / Leonardo / Recraft`). |
| `34` | **[P2]** | **Read-Only EXIF metadata fact check (`NO_META` vs `HAS_META`)** | Non-destructive binary report recording `NO_META` vs `HAS_META` per image alongside `Make/Model`, `Software`, `Artist/Copyright`, and `DateTimeOriginal + OffsetTime`, while warning on private `GPS` coordinate leaks, third-party domain copyrights, or corrupted `????` 7-bit ASCII strings. |
| `35` | **[P1]** | **Video player playback, posters & WebVTT captions** | Self-hosted `.mp4` videos use H.264 with `+faststart`, declare `.webp` poster frames and valid `.vtt` tracks, and embedded YouTube/Vimeo iframes play without age/embed blocks. |
| `36` | **[P1]** | **Favicons (`48×48` multiple) & Web App Manifest** | `/favicon.ico` returns `200 OK` at a multiple of `48×48px` (Google Search SERP requirement) alongside `apple-touch-icon` (`180×180`); sites claiming installable PWA features expose a valid `manifest.webmanifest` and `theme-color`. |
| `37` | **[P1]** | **Google Preferred Sources button hygiene** | If a Google Preferred Sources link is present, `?q=` passes only the clean domain/subdomain (never a subfolder path) and no unconfigured `publication-id-free` script remains. |

---

## 5. Calculators, Filters & Interactive Widgets (5 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `38` | **[P0]** | **Mathematical accuracy & copy parity** | Interactive calculators compute accurate results (without floating-point `1.16666667` artifacts) using the exact same rates, tiers, and limits stated in prose and tables. |
| `39` | **[P1]** | **`375px` result layout & locale number formatting** | Calculator output cards fit cleanly on `375px` without clipping large numbers and format currencies/decimals properly via `Intl.NumberFormat`. |
| `40` | **[P1]** | **Boundary & edge-case input handling** | Entering `0`, negative values, empty strings, or out-of-range numbers shows a helpful validation message rather than `NaN`, `Infinity`, or negative totals. |
| `41` | **[P1]** | **SSR crawlability & clean filter URLs** | Filtered lists render core items in server-side HTML for crawlers, client-side filtering does not spawn indexable `?filter=` URL bloat, and zero-match states offer a working `'Reset'` button. |
| `42` | **[P2]** | **Copy-to-clipboard, accordions & ARIA live states** | Copy buttons write to the clipboard with `aria-live` feedback, filter toggles maintain `aria-pressed`, and FAQ accordions toggle `aria-expanded` cleanly. |

---

## 6. Copy, Localization & Content Integrity (5 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `43` | **[P0]** | **Zero leftover placeholders or broken Markdown blocks** | Copy contains zero forgotten markers (`TODO`, `lorem ipsum`, `[INSERT]`, `{page_url}`), raw LaTeX, `<!-- raw HTML omitted -->` comments, or 4-space-indented HTML rendered as `<pre><code>`. |
| `44` | **[P0]** | **Consistent brand naming & zero template donor leaks** | Brand/site naming is consistent across logo, `<title>`, `H1`, `og:site_name`, JSON-LD, `alt` text, and legal pages, with zero leftover names from starter templates or prior domains. |
| `45` | **[P0]** | **Cross-section numerical & factual consistency** | Prices, percentages, counts, limits, dates, and ratings match across Hero blocks, comparison tables, FAQs, `<meta description>`, and `JSON-LD`. |
| `46` | **[P1]** | **Complete localization & clean UTF-8 encoding** | Zero mojibake characters (`Ã©`, `â€”`, `Ã¼`, `â€™`), untranslated UI buttons/toasts/404 pages, or mismatched locale currency/date formats. |
| `47` | **[P1]** | **Heading hierarchy (single `H1`) & content depth** | Every page has exactly one `<h1>`, logical `H2 -> H3` nesting without skipped levels, scannable paragraph lengths, and substantive content (`>=300–400` words on non-utility pages). |

---

## 7. Anti-AI Forensics: Formatting, Em-Dash, Code, Visual & Facts (10 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `48` | **[P0]** | **Em-dash overuse (`—`, `U+2014`) & formulaic arrow chains (`→`)** | Scans prose, headings, tables, `alt` attributes, `<title>`, `<meta description>`, and `JSON-LD` for heavy LLM em-dash (`—` / `&mdash;`) punctuation and synthetic arrow chains (`Step A → Step B → Result`). |
| `49` | **[P1]** | **AI list formatting (`Bold Term: description`), `<strong>` spam, raw Markdown & Title Case** | Flags stereotypical LLM formatting: (1) cloned `<li><strong>Term:</strong> explanation` bullet lists (`>=55%` of list items); (2) `3+` `<strong>/<b>` highlights in a single paragraph; (3) unrendered `**bold**`, `###`, or `[text](url)` syntax; (4) English `Title Case` headings on non-English locales where Sentence case is standard. |
| `50` | **[P1]** | **Hidden zero-width LLM Unicode watermarks** | Scans HTML and prose for invisible clipboard/watermark control characters: zero-width space (`U+200B`), zero-width non-joiner (`U+200C`), stray non-emoji joiner (`U+200D`), word joiner (`U+2060`), soft hyphen (`U+00AD`), and mid-file BOM (`U+FEFF`). |
| `51` | **[P1]** | **Sentence rhythm (`Burstiness CV`), AI clichés & section symmetry** | Measures sentence-length coefficient of variation (`CV >= 0.35` vs monotonous 16–20 word LLM sentences), symmetric `'intro -> 3 bullets -> summary'` cloning under every `H2`, and stock LLM filler (`'delve into'`, `'in today's fast-paced world'`, `'game-changer'`, `'seamless'`, `'rich tapestry'`, plus DE/FR/PL/UK equivalents). |
| `52` | **[P1]** | **Zipf's Law & natural keyword density (`<=3.3%`)** | Ensures word frequency follows natural human language distribution: commercial terms never outrank primary function words (`the/and/to`), and no single content word exceeds `3.0–3.3%` density. |
| `53` | **[P0]** | **Leftover AI-coder ('vibecoding') comments & fake placeholder contacts** | Checks HTML/CSS/JS source for scaffolding comments (`// Simulated API`, `/* Add your logic here */`, `// Placeholder`, `Generated by...`) and fictional entities (`example@example.com`, `+1 (555)`, `123 Main St`, `Acme Corp`, `John Doe / Jane Smith`). |
| `54` | **[P1]** | **Visual 'AI-Slop' UI clichés (gradient text, emojis, pill spam)** | Detects generic AI-generated landing-page tells: CSS `background-clip: text` gradient headings, neon purple glow borders, decorative emojis (`🚀✨⚡🔒💎🔥`) instead of vector SVG icons in headings/buttons, `>12` rounded `border-radius: 9999px` pill badges, and repetitive uppercase kickers above every `H2`. |
| `55` | **[P1]** | **Grid variety, fake FOMO counters & cloned testimonials** | Flags back-to-back identical 3-column icon-card grids, countdown timers that reset on page refresh, fake JS `'4,512 users online'` counters, and cloned `5★` `'First Name + City'` reviews. |
| `56` | **[P1]** | **Indirect AI-image footprints without EXIF** | Even when EXIF is stripped (`NO_META`), detects: (1) generator filenames (`ChatGPT_Image`, `DALL-E`, `ComfyUI_`, `Midjourney`, `Leonardo_`, `flux_`, bare UUIDs); (2) uncropped raw generator dimensions (`1024×1024`, `1792×1024`, `1024×1792`, `1344×768`) or stretched aspect ratios; (3) hotlinked stock/avatar placeholder APIs (`unsplash.com`, `pravatar.cc`, `randomuser.me`, `picsum.photos`, `placehold.co`); (4) large primitive code-drawn inline `<svg>` diagrams used in place of real screenshots. |
| `57` | **[P0]** | **Hallucinated external links (`404/NXDOMAIN`), fake Trustpilot badges & year conflicts** | Probes external editorial citations in prose for `404 / 410 / NXDOMAIN` (catching hallucinated LLM URLs), flags static `'Trustpilot 4.9★'` claims lacking a live profile link, and checks year consistency across `<title>`, copy, `JSON-LD`, and footer copyright `©`. |

---

## 8. Indexing Readiness, Meta & Schema.org (11 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `58` | **[P0]** | **All 3 `noindex` locks cleared on production** | Confirms production pages are open across all three layers: (1) no `<meta name="robots" content="noindex">`, (2) no global `X-Robots-Tag: noindex` HTTP header, and (3) no `Disallow: /` in `/robots.txt`. |
| `59` | **[P0]** | **Staging / preview environments closed from indexing** | Staging subdomains and preview URLs (`*.vercel.app`, `*.netlify.app`, `*.web.app`, `staging.*`) enforce `X-Robots-Tag: noindex, nofollow` or HTTP authentication so staging clones never leak into Google. |
| `60` | **[P0]** | **Live Googlebot, Bingbot & AI-bot access without WAF blocks** | Direct fetches with `Googlebot`, `Bingbot`, and `OAI-SearchBot` User-Agents return real `200 OK` HTML/XML rather than WAF `403` blocks or JS bot challenges (`'Just a moment...'`). |
| `61` | **[P0]** | **Self-referencing `canonical` & single `<head>` element** | Every indexable page emits one `<head>` and an exact self-referencing `<link rel="canonical">` matching the scheme, host, and trailing-slash convention in `sitemap.xml`. |
| `62` | **[P0]** | **Valid `JSON-LD` without double-escaping** | All `<script type="application/ld+json">` blocks parse as valid JSON without double-escaped quotes (`\"\"`) or `\u0026` artifacts and pass Rich Results validation. |
| `63` | **[P1]** | **Clean `sitemap.xml` & genuine `<lastmod>` timestamps** | `sitemap.xml` serves `application/xml`, includes only canonical `200 OK` URLs (zero `301`, `404`, or `noindex` URLs), and emits authentic per-page `<lastmod>` dates rather than a single uniform build date. |
| `64` | **[P1]** | **Unique, untruncated `Title` & `Meta Description`** | Every page has a unique `<title>` (`<=60–65` chars) and unique `<meta name="description">` (`120–155` chars), plus `max-image-preview:large`. |
| `65` | **[P1]** | **Schema.org alignment with visible content** | `BreadcrumbList` appears only on internal pages, `FAQPage` answers match visible FAQs, `Organization.sameAs` contains only live `HTTP 200` profiles, and no fabricated `AggregateRating` markup is present. |
| `66` | **[P1]** | **Complete OpenGraph & Twitter Card metadata** | Public pages define `og:title`, `og:description`, `og:site_name`, `og:url`, `twitter:card="summary_large_image"`, and a live `1200×630` `og:image` (`200 OK`). |
| `67` | **[P1]** | **Accurate `<html lang>` & reciprocal `hreflang`** | `<html lang="...">` matches the page language/region; multilingual sites maintain 100% reciprocal `hreflang` links + `x-default` with zero links to `404` or redirects. |
| `68` | **[P1]** | **Proper `404` response & search verification files** | Non-existent URLs return HTTP `404` (never a `200` Soft-404 or homepage redirect) with `meta noindex` and without `canonical`/`hreflang`; GSC/Bing/IndexNow verification files remain accessible at the webroot. |

---

## 9. Index Analysis & Cannibalization (5 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `69` | **[P0]** | **Live index vs. `sitemap.xml` (`Index Bloat` & `Index Gap`)** | Compares live Google `site:<domain>` / GSC Pages against `sitemap.xml` to catch **Index Bloat** (tag/author archives, pagination, `?filter=` parameters, tracking slugs, old drop URLs) and **Index Gaps** (money pages stuck in `'Crawled - currently not indexed'`). |
| `70` | **[P0]** | **User-declared vs. Google-selected canonical parity** | Verifies in GSC URL Inspection / Pages that `'Duplicate, Google chose different canonical than user'` is `0` across core pages. |
| `71` | **[P0]** | **Zero protocol, `www`, trailing-slash, or case duplicates in SERPs** | Checks `site:<domain> inurl:www`, `site:<domain> -inurl:https`, and `site:<domain> inurl:index.html` to confirm single-host canonical indexing. |
| `72` | **[P0]** | **On-Page intent, `Title`, `H1` & anchor cannibalization matrix** | Enforces `1 search cluster = 1 URL`: flags any pair of same-language content pages with exact duplicate Titles/H1s or `>=60%` Jaccard keyword overlap, or child pages cannibalizing the homepage's primary head term. |
| `73` | **[P0]** | **Live SERP & GSC query cannibalization (`1 query -> 2+ URLs`)** | Analyzes GSC `Query × Page` data (`--gsc-csv`) and `site:<domain> "<keyword>"` checks to flag queries where a secondary URL siphons `>=15%` of impressions, recommending `301` consolidation or intent separation. |

---

## 10. `robots.txt`, `llms.txt` & AI Crawlers (6 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `74` | **[P0]** | **`/robots.txt` availability & canonical `Sitemap:`** | `/robots.txt` returns `200 OK` (`text/plain`), blocks non-public utility routes (`/api/`, `/admin/`, `/go/`), and declares `Sitemap: https://<this-domain>/sitemap.xml` with zero leftover staging domains. |
| `75` | **[P1]** | **Zero `Disallow` + `meta noindex` conflicts** | URLs carrying `meta noindex` for index removal are not simultaneously blocked via `Disallow` in `robots.txt` (so crawlers can actually read the `noindex` directive). |
| `76` | **[P1]** | **Explicit `Allow` for AI search citation bots** | `/robots.txt` permits citation-driving AI search crawlers (`OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `Claude-SearchBot`, `Applebot`, `Googlebot`, `Bingbot`). |
| `77` | **[P1]** | **`Content-Signal` policy & junk-scraper blocks** | Optional `Content-Signal` policy declared alongside `Disallow: /` blocks for aggressive non-search scrapers (`Bytespider`, `PetalBot`, `MJ12bot`, `BLEXBot`, `DotBot`). |
| `78` | **[P1]** | **`/llms.txt` and `/llms-full.txt` availability** | `https://<domain>/llms.txt` and `/llms-full.txt` return `200 OK` with `Content-Type: text/plain; charset=utf-8` (not `404` or HTML fallbacks) and are not blocked by WAF for AI User-Agents. |
| `79` | **[P1]** | **`llms.txt` entity accuracy & live URL hygiene** | Links and entity descriptions inside `llms.txt` / `llms-full.txt` match the live production domain (`200 OK`) without draft slugs or outdated brand names. |

---

## 11. Server, DNS, SSL & Deployment (14 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `80` | **[P0]** | **Authoritative NS delegation & healthy DNS zone** | Domain delegates to active authoritative nameservers and public resolvers (`8.8.8.8`, `1.1.1.1`) return `NOERROR` with valid `A`/`AAAA` records (zero `REFUSED` or `SERVFAIL`). |
| `81` | **[P0]** | **Zero duplicated domain suffixes in DNS zone (`domain.tld.domain.tld`)** | Relative DNS zone labels (`@`, `www`, `mail`, `_dmarc`, `<selector>._domainkey`) are entered without accidentally duplicating the domain suffix (`example.com.example.com`). |
| `82` | **[P0]** | **Valid SSL/TLS certificate & unobstructed ACME renewal** | Certificate covers apex + `www` with `>14` days remaining, and `/.well-known/acme-challenge/` is excluded from rewrite rules / symlink restrictions so automated Let's Encrypt / ACME renewals never fail with `403`. |
| `83` | **[P0]** | **Single-hop `301/308` host & protocol canonicalization** | `http://domain`, `http://www.domain`, and non-canonical `www`/apex variants redirect in **1 direct permanent hop** to the canonical HTTPS origin. |
| `84` | **[P0]** | **`/index.html` deduplication without redirect loops** | Direct requests to `/index.html` and `/section/index.html` `301`-redirect to clean trailing-slash URLs (`/` and `/section/`) without triggering `DirectoryIndex` loops. |
| `85` | **[P0]** | **Web server config syntax & directory listing disabled** | Server rules (`.htaccess` / Nginx conf) contain pure ASCII directives (zero homoglyph typos), disable directory indexing (`Options -Indexes` / `autoindex off`), and pass config validation. |
| `86` | **[P0]** | **Atomic deployment preserving `.well-known/` and data directories** | Deploy scripts create a rollback backup and exclude `/.well-known/`, persistent uploads/form data, and search verification files from clean-wipe overwrites. |
| `87` | **[P1]** | **DNS propagation verification prior to ACME issuance** | New domains verify global `A`/`AAAA` propagation on `1.1.1.1` / `8.8.8.8` before triggering ACME SSL issuance to avoid Let's Encrypt rate-limit lockouts. |
| `88` | **[P1]** | **HTTP security headers (`HSTS`, `nosniff`, `Referrer-Policy`)** | HTTPS responses include `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, and `Referrer-Policy: strict-origin-when-cross-origin`. |
| `89` | **[P1]** | **Tiered `Cache-Control`, compression & asset fingerprinting** | Brotli/Gzip compression enabled; HTML/XML/TXT/JSON use short TTLs (`0–300s`) for instant content updates, while fingerprinted CSS/JS/WebP/WOFF2 assets use 1-year `immutable` caching. |
| `90` | **[P1]** | **Scanner & dotfile blocking (`.git`, `.env`, `*.bak`, unused `/wp-login.php`)** | Automated vulnerability probes to `/.git/`, `/.env`, `*.bak`, or unused CMS admin endpoints on static sites are rejected cleanly (`403/404`). |
| `91` | **[P1]** | **Public directory listing disabled (`Index of /`)** | Probing common asset directories (`/assets/`, `/images/`, `/uploads/`, `/wp-content/uploads/`) returns `403/404` or a clean index rather than exposing raw `"Index of /"` file listings. |
| `92` | **[P1]** | **HTTP compression (`Brotli / Gzip`) & server version hygiene** | Text responses (`text/html`, CSS, JS, JSON, SVG) support `br` or `gzip` compression and response headers avoid leaking vulnerable minor runtime versions (`X-Powered-By`). |
| `93` | **[P2]** | **Minified production CSS/JS & zero exposed `.map` source maps** | Production stylesheets and JS bundles are minified through the active build pipeline and do not expose full proprietary source trees via publicly downloadable `*.js.map` files. |

---

## 12. Domain Email DNS & Contact Address Health (6 Checks — Zero Credentials Needed)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `94` | **[P0]** | **Valid `MX` records & resolvable mail hostnames** | Public DNS (`8.8.8.8` / `1.1.1.1`) returns valid `MX` records for the apex domain and every declared mail exchange hostname resolves to an active `A`/`AAAA` IP (not `NXDOMAIN`). |
| `95` | **[P0]** | **Single valid `SPF` (`v=spf1`) record without `+all` open spoofing** | Domain publishes **exactly one** `v=spf1` TXT record (2+ `v=spf1` records trigger an instant SPF `PermError`) ending in `~all` or `-all` (never `+all`). |
| `96` | **[P1]** | **`DMARC` (`_dmarc`) policy & public `DKIM` selector verification** | `_dmarc.<domain>` publishes a valid `v=DMARC1; p=...` policy and active `DKIM` public keys (`<selector>._domainkey`) resolve cleanly in DNS. |
| `97` | **[P0]** | **On-page `mailto:` & contact email domain MX validity** | Every email address displayed on the website (`mailto:` links and contact blocks) belongs to a live domain with valid `MX` records (catching domain typos and placeholder addresses). |
| `98` | **[P1]** | **Optional Owner Self-Check: Inbound contact address delivery** | *(Optional owner check before launching ads — no credentials required by auditor)* Sending 1 external test email to the published contact address (`hello@` / `info@`) arrives cleanly without `550` bounce errors. |
| `99` | **[P1]** | **Optional Owner Self-Check: Outbound contact-form Inbox placement** | *(Optional owner check before launching ads)* Submitting 1 test inquiry through the site's contact form lands in **Inbox** (not Spam) with `SPF=PASS`, `DKIM=PASS`, and `DMARC=PASS`. |

---

## 13. PageSpeed, Console & Code Security (7 Checks)

| # | Priority | Check Name | What It Verifies |
| :---: | :---: | :--- | :--- |
| `100` | **[P0]** | **Zero secrets, API keys, or credentials in code/repo** | Public HTML/JS bundles, config files, and git history contain zero private API keys, SMTP passwords, SSH credentials, or tokens. |
| `101` | **[P1]** | **Zero DevTools Console errors or Network `4xx/5xx` failures** | Browser Console logs `0` uncaught JS errors and Network panel shows `0` failed (`404/500`) font, script, stylesheet, image, or prefetch requests. |
| `102` | **[P1]** | **Accessibility compliance (`axe-core` critical = 0)** | Pages include a keyboard skip-link, visible `:focus-visible` outlines, semantic landmarks, and explicit `<label>` associations on all form fields. |
| `103` | **[P1]** | **PageSpeed Insights (Mobile + Desktop) category scores** | Google PageSpeed Insights achieves green targets: Mobile Performance `>= 90`, Desktop Performance `>= 95`, Accessibility `>= 95`, Best Practices `= 100`, SEO `= 100`. |
| `104` | **[P1]** | **Core Web Vitals (`LCP < 2.5s`, `CLS < 0.1`, `TBT/INP < 200ms`)** | Above-the-fold LCP element loads eagerly with `fetchpriority="high"`, layout shift is near `0.00` (`width`/`height` + `font-display: swap`), and main-thread blocking stays `< 200ms`. |
| `105` | **[P1]** | **Zero render-blocking scripts or unoptimized font chains** | Non-critical `<script>` tags use `defer`/`async`, font origins use `<link rel="preconnect">` (or self-hosted preloaded `.woff2`), and unused page scripts are not loaded globally. |
| `106` | **[P1]** | **Responsive image sizing & total page weight (`< 1.5–2 MB`)** | Zero PageSpeed warnings for oversized images (no `2000px+` originals served into `300px` cards) or legacy raster formats, keeping initial page transfer weight under `1.5–2 MB`. |
