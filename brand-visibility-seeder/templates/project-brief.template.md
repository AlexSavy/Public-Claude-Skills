# Brand Visibility Project Brief

> Fill during Phase 0 Intake Interview before starting registrations. Keep this file local and gitignored.

## 1. Brand & Sources of Truth
- **Brand Name:** `<Brand Name>`
- **Preferred Handle:** `<brandhandle>`
- **Editor / Author Persona (for LinkedIn / Substack / Crunchbase):** `<First Last>`
- **Production Domain:** `https://<yourdomain.com>/`
- **Target GEO & Languages:** `<e.g. US / en-US, CA / en-CA + fr-CA, UA / uk>`
- **Project Type / Vertical:** `<Standard Brand (SaaS / E-com / Local / Media / Agency) OR Regulated Vertical (Finance / Crypto / Health / Legal)>`
- **Website CMS / Hosting Stack:** `<WordPress / Joomla / Hugo / Webflow / Shopify / Static / cPanel>`
- **Network Environment:** `<Clean residential IP / VPN>`
- **Compliance / Responsible Disclaimer (if applicable):** `<e.g. 18+, regional regulator, helpline>`
- **Information Sources (URLs, local repo, brand kit, datasets, logos):**
  - Website repo / deploy access: `<path or None>`
  - Brand visuals source (logo / colors / fonts): `<path or URL>`
  - Core research / benchmark / product facts: `<paths or URLs>`

## 2. Email & Verification Extraction
- **Registration Email:** `info@<yourdomain.com>`
- **Email Status:** `<Ready / Needs domain mail setup first>`
- **Approval Extraction Mode:** `<Auto-IMAP (.env.mail) / Mail CLI or MCP / Manual paste>`
- **Local `.env.mail` Path (gitignored):** `<path>`

## 3. Phone / SMS Strategy
- **Phone / SMS Mode:** `<5sim API (.env.5sim) / Custom SMS API (.env.sms) / User's own SIM / Zero-SMS mode>`
- **SMS Provider & API Docs URL (if Custom API):** `<e.g. SMS-Activate / GrizzlySMS / DaisySMS + docs URL, or N/A>`
- **Local `.env.5sim` / `.env.sms` Path (gitignored):** `<path or None>`
- **Routing Rule:** `Dedicated service numbers for major socials (LinkedIn, Instagram, X, Beehiiv, etc.); generic 'other' only for secondary unlisted sites`
- **SMS Budget Cap (if gateway):** `<e.g. $2.00>`
- **Preferred SMS Countries (if gateway):** `<e.g. canada, england, poland>`

## 4. Platform Selection (Selected vs. Skipped — 40-Platform Catalog)
- **Preset Chosen:** `<White-Hat Full Brand Pack / Automated Browser Pack / Zero-CAPTCHA Fast Batch / Custom>`
- **Selected Platforms (to register):** `<comma-separated list from references/01-proven-platforms.md>`
- **Explicitly Skipped Platforms:** `<comma-separated list — agent MUST NOT touch these>`

## 5. Browser & Tracking
- **Browser Engine:** `Real Google Chrome (CDP port 9222) + Playwright MCP`
- **Cadence:** `Wave 1 Zero-CAPTCHA batch -> Wave 2-3 one platform at a time`
- **Tracker Mode:** `<Local TRACKING.csv / Google Sheet / Both>`
- **Google Sheet URL (if used, Editor access required):** `<URL or None>`
- **Google Sheet Tab Name:** `<yourdomain.com or None>`
- **Output Pack Directory (gitignored):** `<e.g. ./social_pack_brand/>`
