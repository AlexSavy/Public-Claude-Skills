# Brand Visibility Project Brief

> Fill during Phase 0 Intake Interview before starting registrations. Keep this file local and gitignored.

## 1. Brand & Sources of Truth
- **Brand Name:** `<Brand Name>`
- **Preferred Handle:** `<brandhandle>`
- **Founder / Editor Persona (for LinkedIn / Substack / Crunchbase / Product Hunt):** `<First Last>`
- **Production Domain:** `https://<yourdomain.com>/`
- **Target GEO & Languages:** `<e.g. US / en-US, CA / en-CA + fr-CA, DE / de-DE>`
- **Project Type / Vertical:** `<Standard Brand (SaaS / E-com / Local / Media / Agency) OR Regulated Vertical (Finance / Crypto / Health / Legal)>`
- **Website CMS / Hosting Stack:** `<WordPress / Shopify / Webflow / Next.js / Joomla / Static / cPanel>`
- **Network Environment:** `<Clean residential IP / VPN>`
- **Compliance / Responsible Disclaimer (if applicable):** `<e.g. 18+, regional regulator, helpline, or N/A>`
- **Information Sources (URLs, brand kit, datasets, logos):**
  - Brand visuals source (logo / colors / fonts): `<path or URL>`
  - Core research / benchmark / product facts: `<paths or URLs>`

## 2. Website / CMS & Domain / DNS Access Mode
- **Website / `<head>` / Webroot Access (for `<meta>`, `rel="me"`, `/.well-known/`, `Organization.sameAs`):**
  `<Direct Agent Access (path / WP / SFTP) OR No Access — Pause & Wait for User Confirmation>`
- **Domain / DNS Access (for `DNS TXT` / `CNAME` domain checks):**
  `<Direct DNS API/Panel Access OR No Access — Pause & Wait for User Confirmation>`

## 3. Email Discovery & Verification Extraction
- **Chosen Registration Email:** `info@<yourdomain.com>` *(selected from VPS SSH discovery list or provided by user)*
- **Email Status & MX Check:** `<Ready (MX verified) / Created on VPS / External MX>`
- **Approval Extraction Mode:** `<VPS SSH Direct Maildir (.env.ssh) / Auto-IMAP (.env.mail) / Mail CLI or MCP / Manual Pause-and-Wait>`
- **Local `.env.ssh` or `.env.mail` Path (gitignored):** `<path or None>`

## 4. Phone / SMS Strategy
- **Phone / SMS Mode:** `<5sim API (.env.5sim) / Custom SMS API (.env.sms) / User's Own SIM (Pause & Wait) / Zero-SMS Mode>`
- **SMS Provider & API Docs URL (if Custom API):** `<e.g. SMS-Activate / GrizzlySMS / DaisySMS + docs URL, or N/A>`
- **Local `.env.5sim` / `.env.sms` Path (gitignored):** `<path or None>`
- **Routing Rule:** `Dedicated service numbers for major socials (LinkedIn, Instagram, X, Beehiiv, Trustpilot, etc.); generic 'other' only for secondary unlisted sites`
- **SMS Budget Cap (if gateway):** `<e.g. $2.00>`
- **Preferred SMS Countries (if gateway):** `<e.g. canada, england, poland>`

## 5. Platform Selection (Selected vs. Skipped — 40-Platform Catalog with `L1`–`L4` Checks)
- **Preset Chosen:** `<White-Hat Full Brand Pack / Automated Browser Pack / Zero-CAPTCHA Fast Batch / Custom>`
- **Selected Platforms (to register):** `<comma-separated list from references/01-proven-platforms.md>`
- **Explicitly Skipped Platforms:** `<comma-separated list — agent MUST NOT touch these>`
- **Confirmed User Handoff Gates:** `<e.g. User will paste DNS TXT / HTML meta snippets and confirm 'ready'; User will click 1-click CAPTCHAs in Chrome>`

## 6. Browser & Tracking
- **Browser Engine:** `<Native Claude in Chrome (claude --chrome) OR Real Google Chrome (CDP port 9222) + Playwright MCP>`
- **Cadence:** `Wave 1 Zero-CAPTCHA batch -> Wave 2-4 one platform at a time with clean Pause-and-Wait handoffs`
- **Tracker Mode:** `<Local TRACKING.csv / Google Sheet / Both>`
- **Google Sheet URL (if used, Editor access required):** `<URL or None>`
- **Google Sheet Tab Name:** `<yourdomain.com or None>`
- **Output Pack Directory (gitignored):** `<e.g. ./social_pack_brand/>`
