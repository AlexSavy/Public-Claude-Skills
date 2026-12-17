# Selectable 40-Platform Catalog & Wave Playbook

Every platform is organized into **4 Waves** by automation profile and IP/device requirements so **standard brands** (SaaS, e-commerce, local businesses, agencies, publishers) and **regulated verticals** can choose the exact mix they want during **Phase 0 Intake**.

> **Rule:** Present these 4 groups at Phase 0 and let the user choose a preset or pick exact **Include / Skip** platforms. Never touch any platform the user marked as Skipped.

---

## Wave 1 — 100% Zero-CAPTCHA (Pure API or Auto-Email in Real Chrome)

Fastest batch — requires almost zero manual clicks (uses Auto-IMAP or email OTP).

| ID | Platform | Tier | Signup URL | Automation Flow & Exact Notes |
| :-: | :--- | :-: | :--- | :--- |
| 1 | **Telegra.ph** | A | `https://api.telegra.ph` | 100% pure REST API (`createAccount`, `createPage`). Run `scripts/publish_telegraph.py` to publish 1–3 localized articles. Save `access_token` in local vault only. |
| 2 | **Pinterest Business** | A | `https://www.pinterest.com/business/create/` | Zero CAPTCHA. Confirm via email link -> Settings -> Claimed accounts -> copy `<meta name="p:domain_verify" content="..."/>` -> deploy on site -> click Verify -> create 1 board + 2 vertical `1000x1500` pins. |
| 3 | **Substack** | S | `https://substack.com/signup` | Zero CAPTCHA in real Chrome (embedded webviews fail at publish). Email 6-digit code -> create publication -> publish 1 Dofollow research post. |
| 4 | **Medium** | B | `https://medium.com/` | Zero CAPTCHA. Email 6-digit code / magic link -> set `@handle` + bio -> publish 1 original story. |
| 5 | **Quora** | B | `https://www.quora.com/` | Cloudflare Turnstile **auto-passes** in real Chrome with 0 clicks. Email confirmation code -> set password -> add bio + website link. |
| 6 | **Notion** | D | `https://www.notion.so/signup` | Zero CAPTCHA, zero phone. Email 6-digit code -> choose **For personal life / On my own** -> create page -> Share -> **Publish** -> toggle **Search engine indexing (`Discoverable on the web`) ON** (free). |
| 7 | **SpeakerDeck** (`DR 85`) | C | `https://speakerdeck.com/signup` | Cloudflare Turnstile & invisible reCAPTCHA auto-pass in real Chrome with 0 clicks. Activate via email -> fill `/account` (URL + 4 social links) -> upload PDF deck on `/new` (inject small PDF via base64 `DataTransfer` if file chooser restricts paths) -> Save. |
| 8 | **Flickr** (`DR 92`) | D | `https://identity.flickr.com/sign-up` | Zero CAPTCHA. Email 1-click verify -> sign in -> edit description on `/people/<id>` with clickable website + open-dataset links. |
| 9 | **SoundCloud** | D | `https://soundcloud.com/` | Zero CAPTCHA. Confirm via email link -> upload `800x800` avatar, set city/country, add website + social links. |
| 10 | **Vocal.media** | D | `https://vocal.media/` | Zero CAPTCHA. Confirm via email link -> complete author bio. |
| 11 | **Industry / Niche Directory** *(optional)* | C | *(Vertical-specific)* | Optional vertical directory matching the brand's industry (e.g., G2, Capterra, Clutch, AlternativeTo, or local chamber directory). |

---

## Wave 2 — Real Chrome + 1-Click Human CAPTCHA (One Platform at a Time)

Fill every non-CAPTCHA field first, pause cleanly at the challenge, wait for user confirmation, then complete verification & publishing.

| ID | Platform | Tier | Signup URL | Human Gate | Exact Post-CAPTCHA Steps |
| :-: | :--- | :-: | :--- | :--- | :--- |
| 12 | **Bluesky** | B | `https://bsky.app/` | 1x `hCaptcha` | Grab account DID (`did:plc:...`), publish `https://yourdomain.com/.well-known/atproto-did` (see CMS guide in `02-domain-verification-and-schema.md`), verify custom domain handle (`@yourdomain.com`), upload avatar/banner, post 2–3 pinned posts (<300 graphemes each). |
| 13 | **Mastodon.social** (`DR 91`) | B | `https://mastodon.social/auth/sign_up` | 1x `hCaptcha` (on email confirm) | Use flagship `mastodon.social` in real Chrome. Deploy `<link rel="me" href="https://mastodon.social/@handle" />` on production site FIRST -> edit `/profile/edit` -> add Website custom field -> confirm non-null `verified_at` green checkmark via `https://mastodon.social/api/v1/accounts/lookup?acct=<handle>`. |
| 14 | **Internet Archive** | B | `https://archive.org/account/signup` | 1x `reCAPTCHA` | Confirm email -> generate S3 keys at `/account/s3.php` -> upload PDF + CSV + JSON + PNG via S3 API (`timeout=180`, ASCII-only metadata headers — no em-dashes in `x-archive-meta-description`, include `x-archive-ignore-preexisting-bucket: 1`). |
| 15 | **Dev.to** | C | `https://dev.to/enter?state=new-user` | 1x `Turnstile` | Confirm email -> generate API key in Settings -> publish 1 clean technical/open-data article. |
| 16 | **Hashnode** | C | `https://hashnode.com/onboard` | Magic link | Create publication (`<handle>.hashnode.dev`) -> publish via web editor (legacy GraphQL v1 API is retired). |
| 17 | **Note.com** | B | `https://note.com/signup/form` | 1x `reCAPTCHA v2` | Activate via email link -> set `@handle` & display name -> save 140-char bio at `/settings/profile` -> publish 1 structured article at `/notes/new`. |
| 18 | **Discord** | B | `https://discord.com/register` | 1x `hCaptcha` | Verify email -> create Community server -> open Invite modal -> check **"Set this link to never expire"** -> copy permanent `https://discord.gg/...` invite -> post welcome message with site links. |
| 19 | **LinkedIn** | S | `https://www.linkedin.com/signup` | Possible challenge | Fill email/pass/name using a real editor/founder persona. **Quirk:** LinkedIn frequently rejects virtual SMS numbers; if an SMS checkpoint modal appears, closing & retrying can route straight to email-PIN onboarding. Create Company Page once profile warms up. |
| 20 | **Crunchbase** (`DR 91`) | C | `https://www.crunchbase.com/register` | 1x `Turnstile` | Register email account -> link Google or LinkedIn OAuth (fastest, ~1 business day review) to submit the Organization Profile. |

---

## Wave 3 — White-Hat Web, SaaS & SMS-Verified Platforms (Best on Clean Residential IP)

High-authority platforms that work smoothly for **brands on clean residential IPs** (or with phone / SMS gateway verification). For regulated verticals or VPN sessions, warn the user before enabling platforms marked with a caution.

> **SMS Gateway Routing Rule (5sim & Custom API Providers):**
> - **Major platforms ALWAYS require dedicated/targeted service numbers:** query and buy the exact platform slug (e.g. `linkedin`, `instagram`, `twitter`, `facebook`, `tiktok`, `google`, `telegram`, `beehiiv`, `trustpilot`, `discord`, `reddit`, `github`). Never burn generic `other` numbers on major social networks.
> - **Generic (`other`) numbers** are strictly for secondary or unlisted platforms that have no dedicated service product.
> - **Custom SMS providers:** If the user chose an alternative SMS API in Phase 0 (SMS-Activate, GrizzlySMS, DaisySMS, OnlineSim, TextVerified, etc.), consult its API docs, map the exact service code for each target platform, and apply the same price-check -> buy -> poll -> finish/cancel/ban discipline.

| ID | Platform | Tier | Signup URL | Gate / Best Environment | Exact Setup & Niche Notes |
| :-: | :--- | :-: | :--- | :--- | :--- |
| 21 | **Beehiiv** | A | `https://app.beehiiv.com/signup` | PerimeterX Press & Hold + SMS (`scripts/5sim_otp.py` or own phone) | Select country -> pass PerimeterX -> enter 6-digit SMS -> choose **14-day no-CC trial (auto-downgrades to Free Launch)** -> disable **Automatic UTM tagging** -> publish 1 **Web only** Dofollow post with clean slug. |
| 22 | **X (Twitter)** | S | `https://x.com/i/flow/signup` | Clean IP + Arkose / phone or webcam check | Run in visible real Chrome on a clean IP (with webcam/phone available if prompted). Set `@handle`, `800x800` avatar, `1500x500` banner, bio + canonical URL, and pin 1 launch thread. |
| 23 | **Reddit** | S | `https://www.reddit.com/register/` | Clean IP + Enterprise reCAPTCHA | Register brand/founder account on clean residential IP. Complete profile bio + social links first; warm up naturally before sharing domain links (brand-new domains in regulated niches risk Day-0 spam filters). |
| 24 | **Trustpilot** | S | `https://signup.business.trustpilot.com/` | Business domain email + mandatory phone (Step 3) | Claim company profile with `info@<domain>` -> complete phone verification -> add company description, logo, category, and official URL. |
| 25 | **GitHub** | B | `https://github.com/signup` | Clean IP + Arkose puzzle | Ideal for white-hat SaaS, tech, and open-data brands: create user + Organization (`github.com/<brand>`), add verified domain (`TXT` record), publish README + open dataset repo. *(Caution: avoid VPN + gambling links on Day 0.)* |
| 26 | **Linktree** | D | `https://linktr.ee/register` | Clean IP + email verify | Great white-hat link-in-bio hub connecting homepage + all live profiles. *(Caution: Trust & Safety auto-moderates gambling/restricted links — keep white-hat only.)* |
| 27 | **Product Hunt** | C | `https://www.producthunt.com/` | SSO login (Google / X / LinkedIn) | Ideal for white-hat SaaS, apps, and tools: sign in via Google/X/LinkedIn SSO -> complete Maker profile -> schedule Product Launch page with gallery & canonical URL. |
| 28 | **IndieHackers** | B | `https://www.indiehackers.com/` | SSO login (Google / X) | Ideal for white-hat SaaS & founder-led projects: sign in via SSO -> create Product page with website link + intro milestone post. |
| 29 | **Tumblr** | C | `https://www.tumblr.com/register` | Clean IP + email verify | Good brand microblog/journal (`<brand>.tumblr.com`). *(Caution: avoid datacenter VPNs on Day 0.)* |
| 30 | **Qiita** | C | `https://qiita.com/signup` | Clean IP + reCAPTCHA | High-DR developer platform (especially strong for JP/tech white-hat brands): publish 1 clean engineering/architecture note. |
| 31 | **Gravatar / WordPress.com** | D | `https://gravatar.com/` | Regular browser (**non-CDP**) | WordPress.com's `blackbox-api` blocks CDP-attached Chrome — user registers in a normal browser window (1 min) using `info@<domain>`, uploads brand avatar + verified profile links (`sameAs` hub). |
| 32 | **Twitch** | D | `https://www.twitch.tv/signup` | Regular browser (**non-CDP**) | Twitch Integrity API blocks CDP-attached Chrome — user registers in a normal browser window if video/live streaming is part of the brand plan; agent supplies bio, panels & links. |

---

## Wave 4 — Major Consumer Social, Video & Local Platforms (Clean Device / Mobile App + Agent-Assisted)

Essential for **white-hat consumer, e-commerce, local, and SaaS brands**. Because Meta, TikTok, YouTube, Telegram, and Google Business Profile enforce mobile-app, clean residential IP, or aged Google account checks, the **agent prepares every asset (avatar, banner, localized bio, launch posts/captions, links)** and guides the user through the quick registration/verification step on their clean device/browser — then wires the live URLs into `Organization.sameAs` and the tracker.

| ID | Platform | Tier | Signup / Setup URL | Human / Device Requirement | Agent-Prepared Kit & Post-Signup Automation |
| :-: | :--- | :-: | :--- | :--- | :--- |
| 33 | **Instagram** | A | `https://www.instagram.com/accounts/emailsignup/` (or mobile app) | Clean residential IP / mobile app (Meta flags datacenter/VPN signups for video-selfie) | Switch to **Professional / Business** account -> agent supplies `800x800` logo, 150-char bio, canonical URL, and 3–5 launch carousel/post captions + hashtags. |
| 34 | **Facebook Page** | A | `https://www.facebook.com/pages/create/` | Aged personal FB / Meta Business Suite on clean IP | Create official Brand Page (linked to Instagram in Meta Business Suite) -> agent supplies cover banner, About copy, website URL, `info@<domain>`, and pinned launch post. |
| 35 | **Threads** | A | `https://www.threads.net/` | 1-click import from Instagram account | Instant Tier-A social mirror linked to Instagram -> set canonical website URL + pinned intro thread. |
| 36 | **TikTok** | A | Mobile app (`TikTok` iOS/Android — web forces app download) | Mobile app registration | Register `@<brand>` Business/Creator account -> agent provides avatar, bio, link-in-bio, and launch video scripts. |
| 37 | **YouTube** | S | `https://www.youtube.com/channel_switcher` | Aged brand Google account (+ SMS if new) | Create Brand Channel -> agent supplies channel banner (`2560x1440`), `800x800` icon, keyword-rich About description + links; supports future upload automation via YouTube Data API v3. |
| 38 | **Telegram Channel** | A | Mobile app (`Telegram` iOS/Android) | Mobile app required for new accounts | User creates public `@<brand>` channel in 30s on phone + creates bot via `@BotFather` (adds bot as channel admin) -> agent automates **100% of channel publishing** via Telegram Bot API. |
| 39 | **Google Business Profile** | A | `https://business.google.com/` | Physical business address or verified service area + video verification | Mandatory for local white-hat businesses: agent prepares NAP (Name, Address, Phone), primary/secondary categories, services, Q&A, and initial Google Posts. |
| 40 | **Optional White-Hat Directories** *(TrustMRR / ScamAdviser / Wikidata)* | C | `https://trustmrr.com/` · `https://www.scamadviser.com/` · `https://www.wikidata.org/` | SaaS revenue API (TrustMRR), company docs (ScamAdviser), or independent press citations (Wikidata) | Enable only when prerequisites exist: verified Stripe/Paddle key for SaaS MRR listings, corporate registration docs for trust portals, or third-party press coverage for Wikidata notability. |
