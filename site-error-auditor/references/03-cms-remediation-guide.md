# CMS-Agnostic Developer & Site-Owner Remediation Guide

Use this reference when tailoring Section 2 of `AUDIT_REPORT_<domain>_<date>.md` and `FIX_SPEC_<domain>_<date>.md` to the target site's detected stack (**WordPress**, **Joomla**, **Hugo / Static SSGs**, **Webflow / Shopify**, or **Nginx / Apache / Cloudflare**).

---

## 1. Indexing, Canonicals, `robots.txt`, `llms.txt` & `404` Hygiene

| Platform | Where Developers / Site Owners Apply Fixes |
| :--- | :--- |
| **WordPress** | • **Clear `noindex`:** *Settings -> Reading -> uncheck "Discourage search engines"*; inspect per-post *Yoast SEO / Rank Math -> Advanced -> Allow search engines to show this Post = Yes*.<br>• **Canonicals & `sitemap.xml`:** Managed automatically by Yoast SEO (`/sitemap_index.xml`) or Rank Math; flush permalinks (*Settings -> Permalinks -> Save*) after trailing-slash changes.<br>• **`404` Hygiene:** In theme `404.php` (or SEO plugin), ensure HTTP `404` status, `noindex, nofollow`, and disable canonical/hreflang output on `is_404()`.<br>• **`/llms.txt`:** Upload plain-text `llms.txt` to the WordPress webroot (`ABSPATH`) or serve via a lightweight rewrite/plugin with `Content-Type: text/plain; charset=utf-8`. |
| **Joomla** | • **Global SEO & Canonicals:** *System -> Global Configuration -> Site -> SEO* (enable *Search Engine Friendly URLs* and *Use URL Rewriting* with `.htaccess` / `nginx.conf`).<br>• **Sitemap & Schema:** Configure via *4SEO*, *OSMap*, or *Route 66* so only published `200 OK` menu items appear in `sitemap.xml`.<br>• **`404` Template:** Ensure `templates/<theme>/error.php` sends `http_response_code(404)` and `<meta name="robots" content="noindex, nofollow">`. |
| **Hugo / Next.js / Static SSGs** | • **Single-pass JSON-LD:** Build the entire `@graph` object as a dictionary/struct and serialize once (`dict ... | jsonify` in Hugo; `JSON.stringify(graph)` in Next.js) — never pre-escape nested strings.<br>• **Authentic `<lastmod>`:** In Hugo `hugo.toml`, enable `enableGitInfo = true` so `sitemap.xml` pulls real per-file Git commit timestamps instead of a single build date.<br>• **`404.html` & `/llms.txt`:** Place `static/llms.txt` (`text/plain`) and exclude `canonical` / `hreflang` partials when `.Kind == "404"`. |
| **Webflow / Shopify** | • **Webflow:** *Site Settings -> SEO -> Indexing* (disable Webflow subdomain indexing `*.webflow.io`, enable auto-generated `sitemap.xml`, set Global Canonical Tag URL to the primary custom domain without trailing-slash mismatch). Upload `llms.txt` or map via Cloudflare Worker if plain-text root hosting is needed.<br>• **Shopify:** Check `theme.liquid` for accidental `{% if template contains ... %} noindex` rules; manage URL redirects under *Content -> Menus -> URL Redirects*; review product tag/vendor collection URLs to prevent Index Bloat. |

---

## 2. Single-Hop `301` Redirects & HTTP Security Headers

### Nginx (`nginx.conf` / site vhost)
```nginx
# 1-hop HTTP/www canonical redirect + /index.html cleanup + baseline security headers
server {
    listen 80;
    listen 443 ssl http2;
    server_name www.example.com;
    return 301 https://example.com$request_uri;
}

server {
    listen 443 ssl http2;
    server_name example.com;

    if ($request_uri ~* "^(.*/)index\.html$") {
        return 301 https://example.com$1;
    }

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Block dotfiles (.env, .git) while keeping /.well-known/acme-challenge/ open for SSL renewal
    location ~ /\.(?!well-known) {
        deny all;
    }
}
```

### Apache (`.htaccess`)
```apache
RewriteEngine On

# Preserve ACME HTTP-01 SSL renewals
RewriteCond %{REQUEST_URI} !^/\.well-known/acme-challenge/

# 1-hop HTTP + www -> canonical HTTPS apex
RewriteCond %{HTTPS} !=on [OR]
RewriteCond %{HTTP_HOST} ^www\.(.+)$ [NC]
RewriteRule ^ https://example.com%{REQUEST_URI} [R=301,L]

# Deduplicate /index.html without DirectoryIndex loops
RewriteCond %{THE_REQUEST} \s/+(.*/)?index\.html[\s?] [NC]
RewriteRule ^ /%1 [R=301,L]

<IfModule mod_headers.c>
    Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
    Header always set X-Content-Type-Options "nosniff"
    Header always set Referrer-Policy "strict-origin-when-cross-origin"
</IfModule>

Options -Indexes
```

---

## 3. Remediating Anti-AI Findings (Editorial & UI Cleanup)

1. **Em-Dashes (`—`, `U+2014`) & Arrow Formulas (`→`):**
   - Replace mechanical LLM `clause — clause` constructions with commas, colons, parentheses, or two crisp sentences.
   - Replace `Step 1 → Step 2 → Step 3` inline arrow strings with semantic `<ol>` ordered steps or clean prose transitions.
2. **Cloned `<li><strong>Term:</strong> description` Lists & `<strong>` Spam:**
   - Convert repetitive bold-colon bullet lists into varied editorial structures: concise plain bullets (when items are short), structured HTML `<table>` comparisons (when comparing attributes/numbers), or narrative paragraphs.
   - Limit `<strong>` tags to at most **1 high-signal phrase per paragraph** (never 3–5 bold fragments per `<p>`).
3. **Sentence Burstiness (`CV < 0.32`) & Zipf Over-Stuffing (`> 3.3%`):**
   - Break monotonous 18-word LLM sentences by alternating short 4–7 word declarative statements with 20–28 word evidence-rich explanations (`CV >= 0.35`).
   - Replace repeated exact-match brand/product nouns with natural pronouns (`it`, `the platform`, `the service`, `this plan`) so commercial keywords never outrank natural function words (`the`, `and`, `to`).
4. **Visual AI-Slop Cleanup:**
   - Remove `background-clip: text` rainbow/purple gradient headings in favor of solid high-contrast brand typography.
   - Replace `🚀✨⚡🔒💎🔥` UI emojis in headings, buttons, and feature cards with consistent `16–24px` inline `<svg>` icons carrying explicit `width` and `height`.
