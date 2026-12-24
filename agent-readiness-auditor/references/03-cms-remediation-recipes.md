# Copy-Paste CMS & Infrastructure Remediation Recipes (`v3.0`)

Reference fixes mapped directly to `v3.0` deterministic check IDs (`R01..G03`).

---

## 1. RFC 9309 `robots.txt` (`R01–R05`, `R16`) — Preserving Protected `Disallow` Rules Across Named AI Groups

> Per RFC 9309 Section 2.2.1, any crawler matching a named `User-agent:` group **completely ignores** `User-agent: *`. Either omit redundant named `Allow: /` groups (so search & user-query bots inherit `User-agent: *` automatically) or repeat protected `Disallow` rules (`/admin/`, `/account/`, `/checkout/`, `/api/`) inside every named group.

```text
User-agent: *
Content-Signal: search=yes, ai-input=yes, ai-train=no
Allow: /
Disallow: /admin/
Disallow: /account/
Disallow: /api/internal/

# Class C & D (Optional): Opt out of model training & commercial scrapers (0 citation penalty)
# Search & User-Query bots (OAI-SearchBot, ChatGPT-User, Claude-SearchBot, PerplexityBot, Googlebot, Bingbot)
# automatically inherit User-agent: * above without losing protected Disallow rules!
User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: CCBot
User-agent: Bytespider
Disallow: /

Sitemap: https://example.com/sitemap.xml
```

---

## 2. Cloudflare WAF & Markdown Content Negotiation (`R06`, `R07`, `D08`)

1. **Eliminate `403` & Intermittent HTTP-200 `"One moment, please"` Challenges (`R06`, `R07`):**
   - Place a **Cloudflare WAF Custom Rule** above Managed/JS Challenge rules:
     - **Expression:** `(cf.client.bot) or (http.request.uri.path in {"/robots.txt" "/sitemap.xml" "/sitemap_index.xml" "/llms.txt"})`
     - **Action:** `Skip` (Super Bot Fight Mode / JS Challenge / Managed Challenge).
2. **Serve Markdown with Mandatory `Vary: Accept` (`D08`):**
   ```http
   Content-Type: text/markdown; charset=utf-8
   Vary: Accept
   ```

---

## 3. Nginx & Apache — Clean `404` on `/.well-known/*` & Secret Path Hardening (`F07`, `F11`, `S03`, `G01`)

### Nginx
```nginx
# Block dotfiles (.env, .git) EXCEPT /.well-known/ (S03)
location ~ /\.(?!well-known).* {
    return 404;
}

# Never fall back to SPA /index.html inside /.well-known/ (F07)
location ^~ /.well-known/ {
    default_type application/json;
    try_files $uri =404;
}

# Redirect /index.html -> / in 1 hop (F11)
if ($request_uri ~* "^(.*/)index\.html$") {
    return 301 $1;
}
```

### Apache (`.htaccess`)
```apache
RewriteEngine On

# 1. Canonicalize /index.html -> / (F11)
RewriteCond %{THE_REQUEST} \s/+(.*/)?index\.html[\s?] [NC]
RewriteRule ^(.*)index\.html$ /$1 [R=301,L]

# 2. Exclude /.well-known/ from CMS/SPA catch-all (F07)
RewriteCond %{REQUEST_URI} ^/\.well-known/ [NC]
RewriteCond %{REQUEST_FILENAME} !-f
RewriteRule ^ - [R=404,L]

# 3. Noindex header on tracked outbound redirect routes if used (G01)
<IfModule mod_headers.c>
  <LocationMatch "^/(out|redirect)/">
    Header set X-Robots-Tag "noindex, nofollow"
  </LocationMatch>
</IfModule>
```

---

## 4. WordPress REST, Next.js & Hugo Fixes (`F15`, `D01`, `D05`, `D07`, `M01`, `G02`)

- **WordPress & Headless WP (`F15`, `G02`):** Ensure `GET /wp-json/` returns a public `200 application/json` root discovery stub (`name`, `url`, `namespaces`) whenever `Link: <.../wp-json/>; rel="https://api.w.org/"` is emitted, while restricting `/wp-json/wp/v2/users` with `401/403`.
- **Next.js App Router (`D01`, `D02`, `D07`):** Server-render primary copy and pricing tables in async Server Components, and set `googleBot: { index: true, follow: true, 'max-snippet': -1, 'max-image-preview': 'large' }` in `app/layout.tsx`.
- **Token Diet (`D05` — `content_share >= 10–15%`, `starts_at_token <= 8,000`):** Externalize large inline `<style>` sheets and inline SVG sprite dumps into cached `.css` / `.svg` assets so `<main>` begins within the first `8,000` HTML tokens.
- **Accessibility Tree & WebMCP (`A02`, `P09`):**
  ```html
  <!-- A02: Unique accessible CTA labels across comparison or pricing cards -->
  <a href="/pricing/enterprise/" aria-label="Compare Enterprise plan details">
    View Details
  </a>

  <!-- P09: Declarative WebMCP tool form -->
  <form toolname="calculate_fee" tooldescription="Calculate net payout and fee for a given amount" action="#calc">
    <label for="amount-input">Amount (USD)</label>
    <input id="amount-input" name="amount" type="number" min="1" value="100" />
    <button type="submit">Calculate</button>
  </form>
  ```
