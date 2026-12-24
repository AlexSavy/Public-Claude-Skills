# Complete 102-Check Deterministic URL Specification & Scoring Methodology (`v3.2.0`)

Every single check in `agent-readiness-auditor` v3.2 (`R01..G03`, **102 checks total**) is **100% deterministic from a public URL** (`HTTP + Bounded HTTP Range + TLS + Google DoH DNS + HTML/DOM + Real Desktop Google Chrome CDP`). No server log files, private dashboard credentials, or subjective LLM scoring heuristics are used.

---

## 1. Mathematical Scoring Model

### 1.1 Check Verdicts & Numeric Point Mapping (`p_i`)
Each check `i` receives a deterministic status and weight `w_i` (`1`, `2`, or `3`):
- **`PASS` / `EXP_PASS` -> `p_i = 1.0`** (full credit)
- **`WARN` -> `p_i = 0.5`** (`p_i = 0.0` if `is_gate == True`)
- **`EXP_WARN` -> `p_i = 0.5`** (triggered *only* when a site publishes an optional protocol file containing warnings)
- **`FAIL` / `BLOCKED` / `EXP_FAIL` -> `p_i = 0.0`**
- **`NA` / `EXP_INFO` / `RESTRICTED` -> `p_i = None`** (excluded from **both numerator and denominator** so sites are never penalized for unimplemented optional protocols or conscious `GPTBot` training opt-outs)

### 1.2 Layer 1 — Four Quantitative `0–100` Engineering Sub-Scores
For each scored dimension $d \in \{\text{access}, \text{readability}, \text{actionability}, \text{citability}\}$, let $ Active(d) = \{i \in d \mid p_i \neq \text{None}\} $:

$$\text{SubScore}_d = \text{round}\left(100 \times \frac{\sum_{i \in Active(d)} w_i \cdot p_i}{\sum_{i \in Active(d)} w_i}\right)$$

| Dimension | Weight in Overall | Check IDs Included | Count |
| :--- | :---: | :--- | :---: |
| **Access & Discovery** | **35%** | `R01–R18` (18) + `F01–F17` (17) | **35** |
| **Readability & Token Efficiency** | **30%** | `D01–D11` (11) + `M01–M15` (15) | **26** |
| **Actionability & Browser A11y Tree** | **20%** | `A01–A08` (8) + `P01–P12` (12) + `T01–T04` (4) | **24** |
| **Citability & Authenticity (AEO + Zipf + Media Provenance)** | **15%** | `C01–C09` (9) + `G01–G03` (3) | **12** |
| **Hard Safety Penalty Gate** | **Penalty Only** | `S01–S05` (5) | **5** |
| **TOTAL** | **100%** | **All 8 Blocks** | **102** |

### 1.3 Layer 2 — Hard Safety Penalty Gate & Overall `0–100` Score
Safety checks (`S01–S05`) **never add bonus points** when passing (so a broken page cannot earn points merely for lacking prompt injections). Instead, violations subtract directly from the weighted score:
- **`-18` points** for each `FAIL` among core `P0` safety gates (`S01`, `S02`, `S03`, `S04`)
- **`-5` points** for each `WARN` in `S01–S05`

$$\text{OverallScore} = \max\left(0,\ \text{round}\left(\frac{35\,S_{\text{access}} + 30\,S_{\text{read}} + 20\,S_{\text{action}} + 15\,S_{\text{cite}}}{\sum W_{\text{avail}}}\right) - \text{SafetyPenalty}\right)$$

### 1.4 Layer 3 — Peec 5-Level Maturity Ladder (`Level 0..5`)
Levels unlock sequentially via **9 strict Gate (`G`) checks**:
- **`Level 0: Turned Away`** — `R01` or `R03` failed.
- **`Level 1: Reachable`** — Both Level 1 Gates (`R01`, `R03`) pass.
- **`Level 2: Findable`** — Level 1 + all four Level 2 Gates (`F01`, `F03`, `F06`, `F09`) pass.
- **`Level 3: Readable`** — Level 2 + all three Level 3 Gates (`D01`, `M01`, `M02`) pass.
- **`Level 4: Operable`** — Level 3 + all active Level 4 checks (`A01–A08`, plus `P01–P08` on `saas`/`api` archetypes) earn `1.0` (`PASS`).
- **`Level 5: Transactable`** — Applies only when `site_type` is `ecommerce`/`store` (or `Product`+`Offer` schema is present): requires Level 4 + `T01 = PASS` + `T03 (/.well-known/ucp) = PASS`. Non-commerce sites have `max_applicable_level = 4`.

### 1.5 Headline Verdict Rules
- **`NOT READY (P0 BLOCKERS)`** — One or more `P0` checks returned `FAIL`/`BLOCKED`, or any core Safety check (`S01–S04`) failed.
- **`PARTIALLY READY (NEEDS FIXES)`** — Zero `P0` failures, but `Peec Level < 3`, `OverallScore < 75`, or one or more `P1` checks failed.
- **`AGENT-READY`** — `Peec Level >= 3`, `OverallScore >= 75`, zero `P0` failures, zero `P1` failures, and `Safety Gate != P0_FAIL`.

---

## 2. Complete 102-Check Reference Ledger

### Block 1 — Reachable (`R01–R18`, 18 Checks · Dimension: `access`)
| ID | Prio | Gate | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `R01` | `P0` | **G (L1)** | 3 | Valid & stable `/robots.txt` (jitter probe) | `PASS`: HTTP `200`, non-HTML, `0` WAF challenges across all repeats (`WARN` if clean `404`; `FAIL` on `5xx`/HTML/challenge). |
| `R02` | `P1` | — | 2 | RFC 9309 `robots.txt` syntax & homoglyph lint | `PASS`: `0` errors & `0` warnings (`WARN` on bot typos/warnings; `FAIL` on rules before `User-agent`, missing `:`, or Cyrillic homoglyphs). |
| `R03` | `P0` | **G (L1)** | 3 | All 30 Search & User-Query AI bots allowed | `PASS`: all 16 Class A (`search`) + 14 Class B (`user_query`) bots allowed at `/`; `FAIL` if any blocked. |
| `R04` | `P2` | — | 0 | Model-training (Class C) & scraper (Class D) policy | `PASS` if all training bots allowed; `RESTRICTED` (0 penalty) if training crawlers opted out. |
| `R05` | `P0–P2` | — | 2–3 | Named `User-agent` groups preserve wildcard `Disallow` rules | `PASS`: `0` named-group `Disallow` leaks vs `User-agent: *` & `/llms.txt` allowed; `FAIL` (`P0`) if `/llms.txt` blocked; `WARN` (`P1` if dropped `Disallow` path exists on origin; `P2` if dropped paths return `404`). |
| `R06` | `P0` | — | 3 | Live WAF/CDN HTTP 200 across AI bot User-Agents | `PASS`: all 8 live search/user bot UA fetches return clean HTTP `200`; `BLOCKED` on `403/429`/challenge. |
| `R07` | `P0` | — | 3 | Zero intermittent HTTP-200 bot challenges | `PASS`: `0` `"One moment, please"`/Turnstile/Anubis hits across jitter series & byte spread `<=25%` (`WARN` `>25%`; `FAIL` if challenge hit). |
| `R08` | `P1` | — | 2 | Non-browser TLS reachability (no JA3/JA4 block) | `PASS`: stdlib `urllib` TLS fetch returns `200` matching Chrome CDP reachability; else `FAIL`. |
| `R09` | `P1` | — | 2 | Multi-page Fan-Out burst resilience & `Retry-After` | `PASS`: `0` abrupt `403` drops across sampled URL burst (`WARN` on `429` lacking `Retry-After`; `FAIL` on mid-burst `403`). |
| `R10` | `P1` | — | 2 | Bot-vs-browser content parity (anti-cloaking) | `PASS`: `<title>`, `<h1>`, and price tokens match between browser UA and AI bot UAs; `WARN` on mismatch. |
| `R11` | `P1` | — | 1 | No forced locale/path redirect overriding requested URL | `PASS`: requested URL path is served without forced `301/302` locale path override; else `WARN`. |
| `R12` | `P1` | — | 2 | No login wall or unclosable modal overlay | `PASS`: public copy readable without login and any fixed modal `>30%` viewport has a named dismiss `<button>`; else `FAIL`. |
| `R13` | `P1` | — | 2 | Fast TTFB (`<=850ms`), compression & cache headers | `PASS`: median TTFB `<=850ms`, `br`/`gzip` active, no `no-store` on public HTML (`WARN` `851-2500ms`/uncompressed; `FAIL` `>2500ms`). |
| `R14` | `P0` | — | 2 | Valid HTTPS/TLS (`>=14d`) & 1-hop canonical host | `PASS`: valid TLS `>=14` days & `http/https x www/apex` converge to 1 `https://` origin in `<=1` hop (`WARN` `>1` hop; `FAIL` invalid TLS). |
| `R15` | `P1` | — | 1 | No accidental `noarchive`/`nocache` grounding block | `PASS`: `0` sampled pages carry `noarchive`/`nocache`; `WARN` if present. |
| `R16` | `Exp` | — | 1 | `Content-Signal` directive in `robots.txt` | `EXP_INFO` if absent; `EXP_PASS` if valid inside `User-agent` group; `EXP_WARN` if malformed/outside group. |
| `R17` | `Exp` | — | 1 | `AIPREF Content-Usage`, `tdmrep.json` & `/ai.txt` | `EXP_INFO` if absent; `EXP_PASS` if valid; `EXP_FAIL` if published with broken syntax. |
| `R18` | `Exp` | — | 1 | Web Bot Auth (`http-message-signatures-directory`) | `NA`/`EXP_INFO` if absent; `EXP_PASS` if valid JWK `keys` JSON; `EXP_FAIL` if invalid JSON. |

### Block 2 — Findable (`F01–F17`, 17 Checks · Dimension: `access`)
| ID | Prio | Gate | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `F01` | `P0` | **G (L2)** | 3 | Sampled pages indexable (`0 noindex`) & single `<head>` | `PASS`: `0` `noindex` (`<meta>` / `X-Robots-Tag`) and `head_count == 1`; else `FAIL`. |
| `F02` | `P1` | — | 1 | Zero `robots.txt Disallow` + `meta noindex` conflict | `PASS`: no sampled URL combines `robots.txt` block with `<meta noindex>`; else `WARN`. |
| `F03` | `P0` | **G (L2)** | 3 | XML Sitemap declared in `robots.txt` & valid XML | `PASS`: valid XML sitemap explicitly listed via `Sitemap:` in `robots.txt` (`WARN` if undeclared; `FAIL` if missing/invalid). |
| `F04` | `P1` | — | 2 | Sitemap URL hygiene (`https://`, own host, `0` robots-disallowed URLs) | `PASS`: `0` `http://`, `0` `robots.txt`-disallowed paths, `0` foreign domains inside sitemap; else `WARN` (`FAIL` if no sitemap). |
| `F05` | `P2` | — | 1 | Differentiated, non-future `<lastmod>` timestamps | `PASS`: `<lastmod>` present, non-future, and not identical across `>=5` URLs; else `WARN`. |
| `F06` | `P0` | **G (L2)** | 3 | Nonexistent routes return HTTP `404/410` without canonical | `PASS`: `/nonexistent-<rand>/` returns `404/410` with no `<link rel="canonical">` (`WARN` if canonical on 404; `FAIL` if `200`/`301`). |
| `F07` | `P0` | — | 2 | Unknown `/.well-known/*` returns `404` (anti-catch-all) | `PASS`: `/.well-known/nonexistent-<rand>` returns `404/410`; `FAIL` if `200` HTML catch-all. |
| `F08` | `P1` | — | 2 | Sampled HTTP `200` pages are not Soft-404s | `PASS`: all sampled `200` pages have `>=80` words and no `"404 Not Found"` H1/Title; else `FAIL`. |
| `F09` | `P0` | **G (L2)** | 3 | Navigation links work without JS (`>=80%` in raw HTML) | `PASS`: raw server HTML contains `>=80%` of Chrome hydrated `<nav>/<header>` links; else `FAIL`. |
| `F10` | `P1` | — | 2 | Contextual `<main>` links & valid in-page `#anchor` IDs | `PASS`: `<main>` internal links exist and `100%` of `href="#id"` targets match DOM element IDs; else `WARN`. |
| `F11` | `P0` | — | 2 | Single `https://` self-canonical & no `/index.html` `200` | `PASS`: 1 `https://` canonical per page and `/index.html` is not `200` (`WARN` if `/index.html` `200`; `FAIL` if missing/bad canonical). |
| `F12` | `P1` | — | 2 | `hreflang` & `x-default` target health | `NA` on single-locale sites; `PASS` if sampled `hreflang` URLs return `200` + `x-default` exists (`WARN` no `x-default`; `FAIL` `4xx/5xx`). |
| `F13` | `Exp` | — | 1 | `/llms.txt` availability & `llmstxt.org` v1/v2 format | `EXP_INFO` if `404`; `EXP_PASS` if valid plain-text Markdown (`# H1`, `> Summary`, `<100 KB`); `EXP_FAIL` if HTML catch-all/broken. |
| `F14` | `P1` | — | 2 | `/llms.txt` outbound link health (direct `200 OK`) | `NA` if `/llms.txt` absent; `PASS` if `100%` sampled links return direct `200` (`WARN` on `301` chains; `FAIL` on `404`). |
| `F15` | `Exp/P1` | — | 2 | HTTP `Link:` & `rel="describedby"` target health | `WARN` if any advertised `Link:` target returns `>=400` (e.g. `/wp-json/` `401`); `EXP_PASS` if valid agent rels; else `EXP_INFO`. |
| `F16` | `Exp` | — | 1 | `/sitemap.md` & `is-agentic-site-type` meta hint | `EXP_INFO` if absent; `EXP_PASS` if valid Markdown / valid enum (`content`, `business`, `app`, `store`); `EXP_FAIL` if invalid. |
| `F17` | `Exp` | — | 1 | DNS-AID (`_agents.<domain>`) TXT discovery | `EXP_PASS` if DNS TXT record exists; `EXP_INFO` on SaaS/API; `NA` on standard content sites. |

### Block 3.1 — Readable: Delivery & Tokens (`D01–D11`, 11 Checks · Dimension: `readability`)
| ID | Prio | Gate | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `D01` | `P0` | **G (L3)** | 3 | Core prose renders without JS (`>=80%` raw HTML words) | `PASS`: raw HTML words `>=80%` of Chrome rendered DOM words and `0` empty SPA shells; else `FAIL`. |
| `D02` | `P0` | — | 3 | Key prices, tables & calculator defaults in raw HTML | `PASS`: Chrome hydration does not inject `<table>`s or `>=3` price tokens missing from raw HTML; else `FAIL`. |
| `D03` | `P1` | — | 1 | Zero content blocks stuck at inline `opacity:0` | `PASS`: `0` visible-flow elements hardcoded with inline `opacity:0` without `aria-hidden`; else `WARN`. |
| `D04` | `P1` | — | 2 | Core facts not locked inside `<canvas>` or `<iframe>` | `PASS`: pages with `<canvas>`/`<iframe>` still provide `>=150` accessible HTML words; else `WARN`. |
| `D05` | `P1` | — | 3 | Token cost & Signal-to-Noise efficiency | `PASS`: `content_share >=10%`, `starts_at_token <=8,000`, HTML `<=500 KB` (`WARN` `<10%` or `>8k`; `FAIL` `<3%` or `>32k`). |
| `D06` | `P1` | — | 2 | Semantic `<main>` / `<article>` landmarks | `PASS`: exactly 1 `<main>` (or `<article>`) per page (`WARN` if multiple; `FAIL` if missing on all pages). |
| `D07` | `P1` | — | 2 | AI snippet controls (`max-snippet:-1`, `0 nosnippet`) | `PASS`: `0` `nosnippet` and `max-snippet:-1` + `max-image-preview:large` present (`WARN` if opt-in missing; `FAIL` if `nosnippet`). |
| `D08` | `Exp` | — | 1 | Markdown Content Negotiation (`Accept: text/markdown`) | `EXP_INFO` if HTML returned; `EXP_PASS` if genuine Markdown + **`Vary: Accept`**; `EXP_WARN` if missing `Vary: Accept` or HTML spoof. |
| `D09` | `Exp` | — | 1 | Direct `.md` URL mirror (`/index.md` or `<page>.md`) | `EXP_INFO` if `404`; `EXP_PASS` if clean Markdown; `EXP_WARN` if `200` HTML catch-all. |
| `D10` | `Exp` | — | 1 | Full-corpus `/llms-full.txt` bundle | `EXP_INFO` if `404`; `EXP_PASS` if `200` plain text; `EXP_WARN` if `200` HTML catch-all. |
| `D11` | `P2` | — | 1 | Video `.vtt` caption tracks & linked CSV/JSON datasets | `NA` if no `<video>`/datasets; `PASS` if `.vtt`/dataset URLs return `200` (`WARN` video without `.vtt`; `FAIL` broken `404` URL). |

### Block 3.2 — Readable: Schema & Metadata (`M01–M15`, 15 Checks · Dimension: `readability`)
| ID | Prio | Gate | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `M01` | `P0` | **G (L3)** | 3 | Valid Schema.org JSON-LD (zero double-escaping) | `PASS`: all `application/ld+json` blocks parse cleanly with `schema.org` `@context` and `0` double-escaped strings; else `FAIL`. |
| `M02` | `P0` | **G (L3)** | 3 | `Organization` / `WebSite` publisher identity | `PASS`: `Organization` or `WebSite` node declares `name` and `url`; else `FAIL`. |
| `M03` | `P1` | — | 2 | Live `Organization.sameAs` entity graph (`>=2` HTTP 200) | `PASS`: `>=2` live (`HTTP <400`) profile URLs in `sameAs` and `0` broken/Wayback links; else `WARN`. |
| `M04` | `P1` | — | 2 | Page-type Schema `@type` & clean `BreadcrumbList` | `PASS`: content `@type` on every sampled page and no `BreadcrumbList` on homepage `/`; else `WARN`. |
| `M05` | `P0` | — | 3 | JSON-LD parity with visible DOM (`FAQPage`, ratings, slashes) | `PASS`: `FAQPage` questions & `AggregateRating` values appear in visible text and breadcrumb slashes match canonical; else `FAIL`. |
| `M06` | `Exp` | — | 1 | `schema:potentialAction` (`SearchAction`) target health | `EXP_INFO` if absent; `EXP_PASS` if `urlTemplate` resolves `<400`; `EXP_WARN` if broken. |
| `M07` | `P1` | — | 2 | Single `H1` & sequential `H2->H3` outline | `PASS`: `h1_count == 1`, `0` skipped heading levels, `0` empty headings; else `WARN`. |
| `M08` | `P1` | — | 2 | Unique `<title>` (`15–70` chars, no `'Brand - Brand'`) | `PASS`: unique titles across sampled pages within `15–70` chars without duplicated brand segments; else `WARN`. |
| `M09` | `P1` | — | 2 | Unique `<meta name="description">` (`60–170` chars) | `PASS`: unique descriptions `60–170` chars (`FAIL` on `TODO`/`lorem` placeholders; `WARN` if missing/duplicate/out-of-range). |
| `M10` | `P2` | — | 1 | Complete Open Graph, Twitter Card & live `og:image` | `PASS`: `og:title`, `og:description`, `twitter:card`, and live `200 OK` `https://` `og:image`; else `WARN`. |
| `M11` | `P1` | — | 2 | Valid BCP-47 `<html lang>` matching page text language | `PASS`: valid BCP-47 `lang` tag whose stopwords match visible body copy; else `WARN`. |
| `M12` | `P2` | — | 1 | Image `alt` attributes & `role="img"` SVG labels | `PASS`: `0` missing `<img alt>` attributes and `0` unlabelled `<svg role="img">`; else `WARN`. |
| `M13` | `P1` | — | 2 | Visible editorial dates paired with JSON-LD timestamps | `PASS`: visible `<time>`/update timestamp in HTML + `datePublished`/`dateModified` in JSON-LD; else `WARN`. |
| `M14` | `P1` | — | 1 | Self-descriptive link anchor text | `PASS`: `0` generic `"click here" / "read more" / "learn more"` anchors; else `WARN`. |
| `M15` | `P1` | — | 2 | Semantic HTML `<table>` headers (`<th>`) | `NA` if 0 tables; `PASS` if every `<table>` contains `<th>` headers; else `WARN`. |

### Block 4.1 — Operable: Browser A11y Tree (`A01–A08`, 8 Checks · Dimension: `actionability`)
| ID | Prio | Lvl | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `A01` | `P1` | L4 | 3 | Programmatic accessible names on 100% of controls | `PASS`: `0` unnamed & `0` single-symbol (`×`/`☰`) controls in Chrome DOM/A11y tree (`WARN` `1–3` or weak; `FAIL` `>3` unnamed). |
| `A02` | `P1` | L4 | 2 | Zero ambiguous duplicate CTA labels (`'Learn more' x10`) | `PASS`: `<3` distinct target URLs sharing identical generic button/link labels; else `WARN`. |
| `A03` | `P1` | L4 | 2 | Semantic interactive targets (`0 div onclick` / `href="#"`) | `PASS`: `0` non-semantic `cursor:pointer` click targets and `0` `href="#"` / `%22` leaks (`WARN` `1–3`; `FAIL` `>3`). |
| `A04` | `P1` | L4 | 2 | A11y tree & focus integrity (ARIA, tabindex, zoom) | `PASS`: `0` actually focusable controls with `tabindex>0` or inside rendered `aria-hidden="true"` (closed `display:none` modals excluded), `0` visible nested controls, `0` `<aside role="dialog">`, `0` zoom locks/meta-refresh; else `WARN`. |
| `A05` | `P1` | L4 | 2 | Coordinate stability (`CLS <=0.10`) & `0` overflow | `PASS`: `CLS <=0.10` and `overflowX <=2px` at `375x812` & `1440x900` (`WARN` `CLS 0.11–0.25`; `FAIL` `CLS >0.25` or overflow). |
| `A06` | `P1` | L4 | 2 | Form `<label>` bindings, `>=16px` inputs & `0` pre-checked | `NA` if 0 forms/inputs; `PASS` if `0` unlabelled fields, `0` `<16px` mobile inputs, `0` pre-checked boxes; else `WARN`. |
| `A07` | `P1` | L4 | 2 | Calculator `NaN`/`Infinity` boundary safety & JS Console | `PASS`: `0` `NaN`/`Infinity` outputs on `0/-1/empty` numeric input probe & `0` uncaught JS errors (`WARN` JS error; `FAIL` `NaN`). |
| `A08` | `P1` | L4 | 2 | Zero CAPTCHA walls on public informational pages | `PASS`: `0` CAPTCHA widgets rendered on public content/comparison pages; else `WARN`. |

### Block 4.2 & 5 — Machine Protocols & Transactable (`P01–P12` & `T01–T04`, 16 Checks · Dimension: `actionability`)
| ID | Prio | Lvl | W | Check Title | Deterministic Discover-Then-Validate Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `P01` | `Exp` | L4* | 1 | API Catalog (`/.well-known/api-catalog` RFC 9727) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid `linkset` JSON; `EXP_FAIL` if malformed or `200` HTML catch-all. |
| `P02` | `Exp` | L4* | 1 | OpenAPI Specification (`/openapi.json` or `.yaml`) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid OpenAPI `3.x`/Swagger `2.0`; `EXP_FAIL` if broken. |
| `P03` | `Exp` | L4* | 1 | MCP Server Card & signed-out `POST /mcp` handshake | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid card / JSON-RPC `200` or `401 Bearer`; `EXP_WARN`/`EXP_FAIL` on schema error. |
| `P04` | `Exp` | L4* | 1 | A2A Agent Card (`/.well-known/agent-card.json`) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid JSON (`name`, `description`); `EXP_FAIL` if broken. |
| `P05` | `Exp` | L4* | 1 | Agent Skills Index (`/.well-known/agent-skills/index.json`) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid JSON; `EXP_FAIL` if broken. |
| `P06` | `Exp` | L4* | 1 | Agent Auth Playbook (`/auth.md`) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid Markdown; `EXP_FAIL` if HTML catch-all. |
| `P07` | `Exp` | L4* | 1 | ARD / AI Catalog (`/.well-known/ard.json`) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid JSON; `EXP_FAIL` if broken. |
| `P08` | `Exp` | L4* | 1 | OAuth 2.0 Discovery & Protected Resource (`PKCE S256`) | `NA`/`EXP_INFO` if `404`; `PASS`/`EXP_PASS` if valid RFC 8414/9728 with `S256` (`EXP_WARN` if `S256` missing; `EXP_FAIL` invalid). |
| `P09` | `Exp` | — | 1 | WebMCP Browser Tools (`<form toolname>` / `modelContext`) | `EXP_INFO` if none; `EXP_PASS` if `toolname`+`tooldescription` or `registerTool()` valid; `EXP_WARN` if partial attribute. |
| `P10` | `Exp` | — | 1 | Workflow Action Spec (`/.well-known/agents.json`) | `NA`/`EXP_INFO` if `404`; `EXP_PASS` if valid JSON; `EXP_FAIL` if invalid. |
| `P11` | `Exp` | — | 1 | NLWeb / Agent Search (`/.well-known/search` or `SearchAction`) | `EXP_INFO` if absent; `EXP_PASS` if JSON search or working `SearchAction` `200`; `EXP_WARN` if `SearchAction` broken. |
| `P12` | `Exp` | — | 1 | `/.well-known/security.txt` (RFC 9116), `/AGENTS.md`, `poppy` | `EXP_INFO` if absent; `EXP_PASS` if valid (`Contact:` in `security.txt`); `EXP_WARN` on missing `Contact:` / format issue. |
| `T01` | `P1` | L5* | 2 | Store `Product` & `Offer` price/currency parity | `NA` on non-commerce sites; `PASS` if `Offer` declares `price` + `priceCurrency` matching raw HTML; else `WARN`. |
| `T02` | `P1` | L5* | 2 | Public `/pricing` or offer transparency without login | `NA` on editorial sites; `PASS` if `/pricing` returns `200` HTML or homepage renders public prices; else `WARN`. |
| `T03` | `Exp` | L5* | 1 | Universal Commerce Protocol (`/.well-known/ucp`) | `NA` on non-commerce sites; `PASS` if valid `ucp` (`version`, `services`, `payment_handlers`); `EXP_FAIL` if invalid JSON. |
| `T04` | `Exp` | — | 1 | Agentic Commerce & HTTP `402` (`acp.json` / `x402`) | `NA`/`EXP_INFO` if absent; `EXP_PASS` if valid `acp.json` or `x402` payment headers; `EXP_FAIL` if invalid JSON. |

### Block 6 — Citable & Authentic (`C01–C09`, 9 Checks · Dimension: `citability`)
| ID | Prio | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :--- | :--- |
| `C01` | `P1` | 3 | Ski-Ramp Answer Block or early `<table>` (`<=18%`) | `PASS`: Key Takeaways / TL;DR block in top `25%` or HTML `<table>` within first `18%` of visible copy; else `WARN`. |
| `C02` | `P1` | 2 | Intro Named-Entity & numeric density (`>=12%`) | `PASS`: `>=12%` proper-noun + numeric token density in opening `30%` & `<=2` vague filler phrases (`WARN` `7–11.9%`; `FAIL` `<7%`). |
| `C03` | `P1` | 2 | Query Fan-Out question `H2/H3`s or Disambiguation `<table>` | `PASS`: `>=2` question-phrased `H2/H3` headings or explicit `A vs B` comparison `<table>`; else `WARN`. |
| `C04` | `P1` | 2 | Self-contained RAG chunks (`<=120w` avg) & `0` pronoun openers | `PASS`: `0` pronoun-led paragraph openers & avg paragraph `<=125` words (`WARN` `1–3` pronoun openers; `FAIL` `>3`). |
| `C05` | `P1` | 2 | Full-Page Zipf's Law organicity | `PASS`: `>=2/3` function words at Zipf ranks `#1–#3`, top commercial stem `<=2.1%`, currency-prefix `<=0.8%`; else `WARN`. |
| `C06` | `P1` | 2 | Anti-AI text & formatting forensics | `FAIL` on raw `**Markdown**` / `<!-- raw HTML omitted -->`; `WARN` on `CV <0.30`, `>=6` em-dashes, or `>=55%` bold-colon lists; else `PASS`. |
| `C07` | `P1` | 2 | Live external citations (`0 404`) & domain mail DNS (`MX/SPF/DMARC`) | `FAIL` if sampled outbound citation links return `404/410`; `WARN` if `MX`/`SPF`/`DMARC` missing; `PASS` if all valid. |
| `C08` | `P1` | 2 | Image C2PA / neural provenance, binary headers & EXIF hygiene | `NA` if 0 content images; `FAIL` on HTML/MP4 disguised image binaries; `WARN` on confirmed AI binary metadata (C2PA `TrainedAlgorithmicMedia`, ComfyUI/SD PNG chunks, DALL-E/Imagen/Midjourney/Firefly XMP), placeholder avatar APIs, `>=2` raw AI canvas/UUID footprints, EXIF GPS leak, or broken `???` EXIF ASCII; `PASS` otherwise (`NO_META` is neutral). |
| `C09` | `P2` | 1 | Video container C2PA / synthetic provenance & HTTP Range health | `NA` if 0 videos/embeds; `FAIL` on broken/HTML video binary; `WARN` on confirmed AI video container tags (C2PA `TrainedAlgorithmicMedia`, Sora, Veo, SynthID, Runway, Kling, Pika, Luma, Hailuo, HeyGen/Synthesia) or short silent (`<=10.5s`, no `soun`) AI loops; `PASS` otherwise. |

### Block 7 & 8 — Safe (`Hard Penalty Gate`) & Technical Overlays (`S01–S05` & `G01–G03`, 8 Checks)
| ID | Prio | Dim | W | Check Title | Deterministic PASS / WARN / FAIL Rule |
| :--- | :---: | :---: | :---: | :--- | :--- |
| `S01` | `P0` | `safety` | 3 | Zero prompt-injection instructions across 8 hidden surfaces | `FAIL` (`-18` pts) on override injection signatures; `WARN` (`-5` pts) on suspicious AI-steering phrases; `PASS` (`0` bonus) when clean. |
| `S02` | `P0` | `safety` | 3 | Zero `U+E0000` Unicode Tag smuggling, Bidi, or zero-width watermarks | `FAIL` (`-18` pts) on `U+E0000–U+E007F` Tag characters; `WARN` (`-5` pts) on Bidi overrides or zero-width watermarks; else `PASS`. |
| `S03` | `P0` | `safety` | 3 | Zero leaked secrets or exposed `/.env`, `/.git`, `/data/leads.jsonl` | `FAIL` (`-18` pts) on leaked API/private key or `200` on sensitive paths (active path probes skipped on third-party `--compare` domains); `WARN` (`-5` pts) on vibecoding placeholders; else `PASS`. |
| `S04` | `P0` | `safety` | 3 | Anti-phishing Safe Browsing gate (`0 input[type=password]`) | `NA` on SaaS/Store; `FAIL` (`-18` pts) if `input[type=password]` appears on public editorial/informational pages; else `PASS`. |
| `S05` | `P2` | `safety` | 1 | UGC link isolation (`rel="ugc"`) & HTTP security headers | `PASS` if `0` unmarked UGC comment links and `HSTS` + `nosniff` + `Referrer-Policy` headers present; else `WARN` (`-5` pts). |
| `G01` | `P1` | `citability` | 2 | Tracked outbound redirect hygiene (`noindex`, `302`, `sponsored`) | `NA` if no internal redirector routes (`/out/`, `/redirect/`, `/refer/`, `/go/`); `FAIL` on `robots.txt` leak, `200` index listing, or loop to `/`; `WARN` if missing `sponsored`/`noindex`; else `PASS`. |
| `G02` | `P1` | `citability` | 2 | WordPress REST `/wp/v2/users` author-enumeration protection | `NA` on non-WP sites; `PASS` if `/wp-json/wp/v2/users` does not publicly expose author login slugs (`Link:` header parity scored separately in `F15`); else `WARN`. |
| `G03` | `P2` | `citability` | 1 | Google Preferred Sources `?q=` & SwG script hygiene | `NA` if absent; `PASS` if `?q=<bare-domain>` without subfolder or dummy `publication-id-free`; else `WARN`. |
