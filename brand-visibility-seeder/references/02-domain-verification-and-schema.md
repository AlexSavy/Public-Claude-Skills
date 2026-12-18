# Domain Ownership Proofs, `Organization.sameAs` & CMS Integration Guide

Wiring all three machine-verifiable domain proofs into your production website upgrades social profiles from unverified accounts into an authoritative entity graph. Every step below works across **WordPress**, **Joomla**, **Hugo / Static Generators**, and **Generic Hosting / cPanel**.

---

## 1. Three High-Trust Domain Verification Proofs

### A. Bluesky Custom Domain Handle (`@yourdomain.com`)

1. Copy your account DID (`did:plc:...`) from **Bluesky Settings → Account → Handle → "I have my own domain" → No DNS panel (HTTP method)**.
2. Serve the exact plain-text single line `did:plc:...` (no HTML, no trailing markup) at `https://yourdomain.com/.well-known/atproto-did`:
   - **WordPress:** Upload `.well-known/atproto-did` to your site root (`public_html/.well-known/atproto-did`) via SFTP/File Manager, or create a rewrite rule / virtual file via a small mu-plugin. Verify `.htaccess` does not block `/.well-known/`.
   - **Joomla:** Upload `.well-known/atproto-did` to your Joomla webroot (`public_html/.well-known/atproto-did`) via SFTP/File Manager. Ensure `.htaccess` allows access to `/.well-known/` before Joomla SEF routing.
   - **Hugo / Static Site Generators:** Place the file at `static/.well-known/atproto-did` (Hugo) or `public/.well-known/atproto-did` (Next.js / Astro / Eleventy) and rebuild.
   - **DNS Alternative (Any CMS / Webflow / Shopify):** Choose the **DNS Panel** tab in Bluesky and add a `TXT` record `_atproto` with value `did=did:plc:...`.
3. Verify `https://yourdomain.com/.well-known/atproto-did` returns `200 OK` with the exact DID string, then click **Verify Text File** in Bluesky.

---

### B. Pinterest Business Domain Claim (`<meta name="p:domain_verify">`)

1. In **Pinterest Business Settings → Claimed accounts → Websites → Claim → Add HTML tag**, copy `<meta name="p:domain_verify" content="<TOKEN>"/>`.
2. Insert the `<meta>` tag inside `<head>` on your homepage:
   - **WordPress:** Paste the verification token in **Yoast SEO → Settings → Site connections → Pinterest** or **Rank Math → General Settings → Webmaster Tools → Pinterest Verification ID** (or inject into `<head>` via **WPCode**).
   - **Joomla:** Add the `<meta>` tag inside `<head>` of your active template's `index.php` (e.g., `templates/<your-template>/index.php`) or via a head-tag system plugin.
   - **Hugo / Static / Custom HTML:** Add inside `<head>` of your root layout template (e.g., `layouts/_default/baseof.html` or `index.html`).
3. Clear page cache/CDN, confirm the tag is visible in page source, and click **Verify** in Pinterest.

---

### C. Mastodon.social Green Verified Link (`rel="me"`)

1. Add `<link rel="me" href="https://mastodon.social/@<handle>" />` inside `<head>` (or as a visible footer link `<a rel="me" href="https://mastodon.social/@<handle>">Mastodon</a>`) **AND DEPLOY FIRST**:
   - **WordPress:** Add via **WPCode** (`Header` snippet), **Yoast SEO** Mastodon profile field, or theme footer link with `rel="me"`.
   - **Joomla:** Add `<link rel="me" href="https://mastodon.social/@<handle>" />` in your active template's `index.php` `<head>` or in a Custom HTML footer module.
   - **Hugo / Static / Custom HTML:** Add inside `<head>` of your root layout template.
2. In Mastodon `/profile/edit` → **Profile metadata** → add row: Label = `Website`, Value = `https://yourdomain.com/`.
3. Verify via Mastodon's public API:
   ```text
   https://mastodon.social/api/v1/accounts/lookup?acct=<handle>
   ```
   Confirm `fields[].verified_at` is a non-null ISO timestamp.

---

### D. Common `DNS TXT` Domain Ownership Proofs & Pause-and-Wait Protocol

Several platforms allow (or require) verifying domain ownership via a `DNS TXT` record at your domain registrar / Cloudflare:
- **Bluesky (DNS method — works on any CMS including Shopify/Webflow):** Host `_atproto` -> Value `did=did:plc:<YOUR_DID>`
- **Pinterest Business (DNS alternative to `<meta>` tag):** Host `@` -> Value `pinterest-site-verification=<TOKEN>`
- **GitHub Organization (green "Verified" badge on `github.com/<org>`):** Host `_github-challenge-<org>` -> Value `<TOKEN>`
- **Meta Business Suite (Facebook Page / Instagram domain verification):** Host `@` -> Value `facebook-domain-verification=<TOKEN>`
- **TikTok Business / Google Search Console (speeds up YouTube & GBP trust):** Host `@` -> Value `tiktok-developers-site-verification=<TOKEN>` or `google-site-verification=<TOKEN>`

**Execution Rule (Direct Access vs. Pause-and-Wait):**
1. **If the user granted DNS/Website access:** Deploy the tag/file/`TXT` record directly.
2. **If the user did NOT grant DNS/Website access:** Output a clear copy-paste block (`Record Type`, `Host/Name`, `Value`, and exact CMS/DNS instructions), **pause, and wait for the user to confirm `"added / deployed"`**.
3. **Always verify live before clicking "Verify" on the platform** so premature clicks do not fail due to cache or DNS TTL propagation:
   ```bash
   # Check DNS TXT propagation publicly:
   nslookup -type=TXT yourdomain.com 1.1.1.1
   nslookup -type=TXT _atproto.yourdomain.com 1.1.1.1
   ```

---

## 2. `Organization.sameAs` JSON-LD Hygiene (Any CMS)

Include **ONLY live, public, HTTP-200, non-moderated** profile URLs in `Organization.sameAs`:

```json
{
  "@context": "https://schema.org",
  "@type": "Organization",
  "@id": "https://yourdomain.com/#organization",
  "name": "Brand Name",
  "url": "https://yourdomain.com/",
  "logo": "https://yourdomain.com/img/logo-512.png",
  "email": "info@yourdomain.com",
  "sameAs": [
    "https://www.linkedin.com/company/...",
    "https://brand.substack.com",
    "https://www.pinterest.com/brand/",
    "https://brand.beehiiv.com/",
    "https://bsky.app/profile/yourdomain.com",
    "https://mastodon.social/@brand",
    "https://medium.com/@brand",
    "https://github.com/brand",
    "https://www.youtube.com/@brand"
  ]
}
```

### Where to Manage `Organization.sameAs` by CMS
- **WordPress:** Add URLs under **Yoast SEO → Settings → Site representation → Other profiles** or **Rank Math → Titles & Meta → Local SEO / Social Meta**, or output a clean `<script type="application/ld+json">` block via WPCode.
- **Joomla:** Configure the **Schema.org — Organization** plugin (Joomla 5 built-in Schema.org) or **Tassos Google Structured Data** extension, or output the JSON-LD snippet in your template `<head>`.
- **Hugo / Static / Custom HTML:** Render the JSON-LD `@graph` block in your root layout `<head>` from a single site data file.

**Never include in `sameAs`:**
- Private, password-gated, or temporary trial URLs
- Moderated or empty pages where links were stripped
- Suspended accounts or login-walled settings URLs

---

## 3. Anti-Spam & Editorial Hygiene for New Brand Accounts

Automated trust-and-safety systems frequently flag brand-new accounts that post aggressive promotional links on Day 0. Follow these rules:
1. **Value-first framing:** Position initial bios and Day-0 posts around clear editorial expertise, product documentation, open benchmarks, or practical guides rather than sales hype.
2. **Real value artifacts:** Back publication links with a genuine PDF guide, slide deck, or open dataset hosted on SpeakerDeck / Internet Archive / GitHub.
3. **Clean canonical links:** Disable automatic UTM wrappers on newsletter platforms (e.g., Beehiiv) when building clean canonical entity references.
4. **Post-creation audit:** Re-check newly created profiles via `scripts/verify_live_profiles.py` 15–30 minutes after publishing to confirm HTTP 200 and zero silent moderation.
