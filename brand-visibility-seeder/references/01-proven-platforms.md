# Selectable 40-Platform Catalog, Difficulty Levels & Verification Matrix

Every platform is organized into **4 Waves** and labeled with its **Difficulty (`L1`–`L4`)** and **Exact Verification Checks** (`Email OTP`, `HTML <meta>`, `/.well-known/ file`, `DNS TXT`, `1-Click CAPTCHA`, `OAuth SSO`, `Phone SMS`, or `Mobile App / Device`) so the user sees the exact effort and requirements **before** choosing which platforms to register or skip during **Phase 0 Intake**.

### Difficulty Scale & Access Handoff Key
- **`L1` — Easy (Fully Automated):** Pure API or Email OTP/activation link only. Zero CAPTCHA, zero website/DNS changes, zero phone.
- **`L2` — Low-Medium (1-Click Gate or Site/DNS Proof):** 1-click human CAPTCHA, OAuth SSO, non-CDP browser, or adding a domain ownership proof (`HTML <meta>`, `<link rel="me">`, `/.well-known/` file, or `DNS TXT`). *If the user did not grant site/DNS access, the agent outputs the exact tag/record, pauses, and waits for user confirmation.*
- **`L3` — Medium-High (Phone/SMS or Strict Clean-IP Gate):** Requires SMS OTP (`5sim` dedicated product, custom SMS API, or user's own phone with Pause-and-Wait) or clean residential IP + Arkose/PerimeterX check.
- **`L4` — High (User Device / Mobile App / Business Proof):** Requires mobile app (TikTok, Telegram), aged Google/Meta account on clean residential IP (Instagram, Facebook Page, Threads, YouTube), or physical/video verification (Google Business Profile). *Agent prepares the complete copy/visual kit and waits for user confirmation.*

---

## Wave 1 — 100% Zero-CAPTCHA (Pure API or Auto-Email in Real Chrome)

Fastest batch — requires almost zero manual clicks when Auto-IMAP is enabled (or pauses cleanly for email codes if manual relay is chosen).

| ID | Platform | Tier | Difficulty | Expected Verification Checks | Signup URL & Exact Flow |
| :-: | :--- | :-: | :-: | :--- | :--- |
| 1 | **Telegra.ph** | A | `L1` | None (pure REST API) | `https://api.telegra.ph` — Run `scripts/publish_telegraph.py` to create account & publish 1–3 articles. Store `access_token` in local vault only. |
| 2 | **Pinterest Business** | A | `L2` | Email link + **HTML `<meta name="p:domain_verify">` tag** in site `<head>` *(or `DNS TXT` `pinterest-site-verification=...`)* | `https://www.pinterest.com/business/create/` — 0 CAPTCHA. Confirm email -> Settings -> Claimed accounts -> deploy `<meta>` or `DNS TXT` (auto or pause-and-wait for user) -> click Verify -> create 1 board + 2 `1000x1500` pins. |
| 3 | **Substack** | S | `L1` | Email magic sign-in link or 6-digit OTP | `https://substack.com/signup` — 0 CAPTCHA in real Chrome. Poll inbox (`--wait 45`), navigate Chrome directly to the Substack magic sign-in URL (or enter OTP) automatically -> create publication -> publish 1 live Dofollow research post. |
| 4 | **Medium** | B | `L1` | Email magic sign-in link or 6-digit OTP | `https://medium.com/` — 0 CAPTCHA. Poll inbox (`--wait 45`), navigate Chrome directly to Medium's magic sign-in URL automatically -> set `@handle` + bio -> publish 1 live original story. |
| 5 | **Quora** | B | `L1` | Email OTP *(Turnstile auto-passes in real Chrome)* | `https://www.quora.com/` — 0 clicks on Turnstile in real Chrome. Confirm email code -> set password -> add bio + canonical URL. |
| 6 | **Notion** | D | `L1` | Email 6-digit OTP | `https://www.notion.so/signup` — 0 CAPTCHA, 0 phone. Choose **For personal life / On my own** -> create page -> Share -> **Publish** -> toggle **Search engine indexing (`Discoverable on the web`) ON**. |
| 7 | **SpeakerDeck** (`DR 85`) | C | `L1` | Email activation link *(Turnstile auto-passes)* | `https://speakerdeck.com/signup` — Activate via email -> fill `/account` (URL + 4 social links) -> upload PDF deck on `/new` -> Save. |
| 8 | **Flickr** (`DR 92`) | D | `L1` | Email 1-click verification link | `https://identity.flickr.com/sign-up` — Verify email -> sign in -> edit `/people/<id>` bio with clickable website + open-dataset links. |
| 9 | **SoundCloud** | D | `L1` | Email activation link | `https://soundcloud.com/` — Confirm email -> upload `800x800` avatar, set city/country, add website + social links. |
| 10 | **Vocal.media** | D | `L1` | Email activation link | `https://vocal.media/` — Confirm email -> save author bio. |
| 11 | **Industry / Niche Directory** *(optional)* | C | `L1–L2` | Business domain email (`info@domain`) | Vertical-specific directory (e.g., G2, Capterra, Clutch, AlternativeTo, or industry portal) -> verify domain email. |

---

## Wave 2 — Real Chrome + 1-Click Human CAPTCHA & Domain Proofs (One Platform at a Time)

Fill every non-CAPTCHA field first, pause cleanly at the challenge (and at any site/DNS proof if user did not grant direct site/DNS access), wait for user confirmation, then complete verification & publishing.

| ID | Platform | Tier | Difficulty | Expected Verification Checks | Signup URL & Exact Post-Check Flow |
| :-: | :--- | :-: | :-: | :--- | :--- |
| 12 | **Bluesky** | B | `L2` | Email + 1x `hCaptcha` + **`/.well-known/atproto-did` file on site** *(or **`DNS TXT` `_atproto`**)* | `https://bsky.app/` — Grab DID (`did:plc:...`), deploy `/.well-known/atproto-did` or `_atproto` DNS TXT (auto if access granted; otherwise pause & wait for user confirmation), verify `@yourdomain.com` handle, upload visuals, post 2–3 pinned posts. |
| 13 | **Mastodon.social** (`DR 91`) | B | `L2` | Email + 1x `hCaptcha` + **`<link rel="me">` tag on site `<head>`/footer** | `https://mastodon.social/auth/sign_up` — Deploy `<link rel="me" href="https://mastodon.social/@handle" />` on production site FIRST (auto or pause-and-wait) -> add Website row in `/profile/edit` -> confirm non-null `verified_at` green badge via API. |
| 14 | **Internet Archive** | B | `L2` | Email link + 1x `reCAPTCHA` + S3 API keys | `https://archive.org/account/signup` — Confirm email -> generate S3 keys at `/account/s3.php` -> upload PDF + CSV + JSON + PNG via S3 API (`timeout=180`, ASCII-only metadata headers). |
| 15 | **Dev.to** | C | `L2` | Email link + 1x `Cloudflare Turnstile` | `https://dev.to/enter?state=new-user` — Confirm email -> generate API key in Settings -> publish 1 technical/open-data article. |
| 16 | **Hashnode** | C | `L1–L2` | Email magic link *(+ optional `DNS CNAME/TXT` if mapping custom subdomain)* | `https://hashnode.com/onboard` — Create `<handle>.hashnode.dev` publication (or custom `blog.yourdomain.com` via DNS CNAME) -> publish via web editor. |
| 17 | **Note.com** | B | `L2` | Email link + 1x `reCAPTCHA v2` | `https://note.com/signup/form` — Activate via email -> set `@handle` -> save 140-char bio -> publish 1 structured article at `/notes/new`. |
| 18 | **Discord** | B | `L2` | Email link + 1x `hCaptcha` | `https://discord.com/register` — Verify email -> create Community server -> set Invite link to **Never Expire** -> post welcome message with canonical links. |
| 19 | **LinkedIn** | S | `L3` | Email PIN + possible CAPTCHA or **Phone SMS checkpoint** | `https://www.linkedin.com/signup` — Use founder/editor persona. Note: LinkedIn often rejects virtual VoIP/SMS numbers; closing & retrying an SMS modal may route to email-PIN onboarding, or use user's own SIM / targeted `linkedin` SMS product. |
| 20 | **Crunchbase** (`DR 91`) | C | `L2–L3` | Email + 1x `Turnstile` + **1-click Google/LinkedIn OAuth** (for Org claim) | `https://www.crunchbase.com/register` — Register email account -> pause for user's 1-click Google/LinkedIn OAuth trust verification (~1 business day review) to publish Organization Profile. |

---

## Wave 3 — White-Hat Web, SaaS & SMS-Verified Platforms (Best on Clean Residential IP)

> **SMS Gateway Routing Rule (5sim & Custom API Providers):**
> - **Major platforms ALWAYS require dedicated/targeted service numbers:** query and buy the exact platform slug (`linkedin`, `instagram`, `twitter`, `facebook`, `tiktok`, `google`, `telegram`, `beehiiv`, `trustpilot`, `discord`, `reddit`, `github`). Never burn generic `other` numbers on major social networks.
> - **Generic (`other`) numbers** are strictly for secondary or unlisted platforms that have no dedicated service product.
> - **User's Own SIM / No-API Mode:** If the user chose their own phone, fill the form up to the phone prompt, pause cleanly, and wait for the user to supply the SMS OTP or confirm completion.

| ID | Platform | Tier | Difficulty | Expected Verification Checks | Signup URL & Exact Setup Notes |
| :-: | :--- | :-: | :-: | :--- | :--- |
| 21 | **Beehiiv** | A | `L3` | Email + PerimeterX Press & Hold + **Phone SMS OTP** *(+ optional `DNS TXT/CNAME` for custom domain)* | `https://app.beehiiv.com/signup` — Pass PerimeterX + SMS (`5sim` `beehiiv`, custom SMS API, or user SIM) -> select **14-day no-CC trial (auto-downgrades to Free Launch)** -> disable **Automatic UTM tagging** -> publish 1 **Web only** Dofollow post. |
| 22 | **X (Twitter)** | S | `L3` | Clean IP + Email OTP + Arkose puzzle + **possible Phone SMS or Webcam Liveness** | `https://x.com/i/flow/signup` — Run in visible real Chrome on clean IP; pause for user on Arkose / SMS / webcam check -> set `@handle`, avatar, banner, bio + URL, and pin 1 launch thread. |
| 23 | **Reddit** | S | `L2–L3` | Clean IP + Email + `Enterprise reCAPTCHA` | `https://www.reddit.com/register/` — Register on clean residential IP -> complete profile bio + social links first; warm up organically before posting domain links. |
| 24 | **Trustpilot** | S | `L3` | **Domain email (`info@domain`)** + **Mandatory Phone SMS (Step 3)** *(+ optional `DNS TXT` / HTML `<meta>` claim)* | `https://signup.business.trustpilot.com/` — Sign up with matching domain email -> complete Step 3 phone check -> fill company profile, category, logo, and official URL. |
| 25 | **GitHub** | B | `L2–L3` | Clean IP + Email OTP + Arkose puzzle *(+ **`DNS TXT` `_github-challenge-<org>`** for Verified Org domain badge)* | `https://github.com/signup` — Create user + Organization (`github.com/<brand>`), publish open repo/README, and add `DNS TXT` record (auto or pause-and-wait) to display the green **Verified** domain badge on the Org profile. |
| 26 | **Linktree** | D | `L2` | Clean IP + Email verification link | `https://linktr.ee/register` — Build white-hat link-in-bio hub connecting homepage + verified social profiles. |
| 27 | **Product Hunt** | C | `L2` | **1-click OAuth SSO** (Google / X / LinkedIn) | `https://www.producthunt.com/` — Pause for user's 1-click SSO login -> complete Maker profile & prepare Product Launch page with canonical URL. |
| 28 | **IndieHackers** | B | `L2` | **1-click OAuth SSO** (Google / X) | `https://www.indiehackers.com/` — Pause for user's 1-click SSO login -> create Product page with website URL + intro milestone post. |
| 29 | **Tumblr** | C | `L2` | Clean IP + Email verification link | `https://www.tumblr.com/register` — Create `<brand>.tumblr.com` microblog + canonical link. |
| 30 | **Qiita** | C | `L2` | Clean IP + Email + `reCAPTCHA` | `https://qiita.com/signup` — High-DR developer platform; publish 1 technical/architecture note. |
| 31 | **Gravatar / WordPress.com** | D | `L2` | **Regular non-CDP browser** + Email OTP *(+ optional `DNS TXT` domain claim)* | `https://gravatar.com/` — WordPress `blackbox-api` blocks CDP Chrome; pause and let user complete 1-min signup in a normal browser window with `info@<domain>`, then add avatar + verified links. |
| 32 | **Twitch** | D | `L2` | **Regular non-CDP browser** + Email OTP | `https://www.twitch.tv/signup` — Twitch Integrity API blocks CDP Chrome; user completes signup in a normal browser window using agent-prepared bio & links. |

---

## Wave 4 — Major Consumer Social, Video & Local Platforms (Clean User Device / Mobile App + Agent Kit)

Agent prepares all visuals, bios, launch posts, and any optional `DNS TXT` / `<meta>` domain verification records, then **pauses and waits for the user to confirm completion** on their clean device/mobile app/Google account before wiring the live URLs into `Organization.sameAs`.

| ID | Platform | Tier | Difficulty | Expected Verification Checks | Setup URL & Agent-Assisted Handoff |
| :-: | :--- | :-: | :-: | :--- | :--- |
| 33 | **Instagram** | A | `L4` | Clean residential IP / Mobile App + **Email or Phone SMS** *(+ optional Meta Business **`DNS TXT` / HTML `<meta>`** domain verify)* | `https://www.instagram.com/accounts/emailsignup/` or mobile app — Switch to Business/Professional account; apply agent-prepared `800x800` avatar, 150-char bio, URL, and launch posts. |
| 34 | **Facebook Page** | A | `L4` | Aged personal FB / Meta Business Suite on clean IP *(+ optional **`DNS TXT` `facebook-domain-verification=...`** or HTML `<meta>`)* | `https://www.facebook.com/pages/create/` — Create official Brand Page linked to Instagram; apply banner, About copy, `info@<domain>`, and optional Meta Business domain verification. |
| 35 | **Threads** | A | `L4` | 1-click import from verified Instagram account | `https://www.threads.net/` — Activate from Instagram login -> paste canonical website URL + pinned intro thread. |
| 36 | **TikTok** | A | `L4` | **Mobile App (iOS/Android)** + Email/Phone OTP *(+ **`DNS TXT` `tiktok-developers-site-verification=...`** for Business domain check)* | Mobile app (`TikTok`) — Register `@<brand>` account on phone -> apply avatar, bio, and link-in-bio. |
| 37 | **YouTube** | S | `L4` | Aged Google Account + **Phone SMS** (to unlock custom features & external description links) | `https://www.youtube.com/channel_switcher` — Create Brand Channel -> apply `2560x1440` banner, `800x800` icon, About description & links (ready for YouTube Data API v3 uploads). |
| 38 | **Telegram Channel** | A | `L4` | **Mobile App (iOS/Android)** + Phone SMS | Mobile app (`Telegram`) — User creates public `@<brand>` channel + adds `@BotFather` bot as admin -> agent automates **100% of channel posts** via Telegram Bot API. |
| 39 | **Google Business Profile** | A | `L4` | Physical address / service area + **Video, Phone, or Google Search Console `DNS TXT` verification** | `https://business.google.com/` — Agent prepares NAP (Name, Address, Phone), categories, services, Q&A, and initial Google Posts; user completes verification step. |
| 40 | **Optional Directories** *(TrustMRR / ScamAdviser / Wikidata)* | C | `L3–L4` | Live Stripe/Paddle API key (TrustMRR), corporate registration docs (ScamAdviser), or independent press citations (Wikidata) | `https://trustmrr.com/` · `https://www.scamadviser.com/` · `https://www.wikidata.org/` — Enable only when the specific prerequisite exists. |
