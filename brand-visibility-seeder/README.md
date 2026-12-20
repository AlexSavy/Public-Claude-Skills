# Brand Visibility & Entity Seeder (`brand-visibility-seeder`)

Single-task, **CMS-agnostic** AI agent skill (**Claude Code** + **Antigravity**, Windows / macOS / Linux) that guides any brand from zero to a verified multi-platform entity graph:
- **Automatic Environment & Browser Readiness Check (`Step 0.0`):** On startup, runs `scripts/check_env.py`, detects whether **Claude's native `Claude in Chrome` (`claude --chrome`)** or **Playwright MCP (`CDP 9222`)** is active, reports your exact machine readiness, and offers 1-command installation for anything missing.
- **Interactive Phase 0 Intake & 40-Platform Picker (`L1`–`L4` Difficulty + Verification Badges):** Collects brand sources, CMS/DNS access preferences (**direct agent access OR clean pause-and-wait handoffs** when you prefer adding DNS TXT records, HTML `<meta>` tags, or SMS codes yourself), email/IMAP auto-approval config, optional phone/SMS setup, tracker preference, and lets you **choose exactly which platforms to register and which to skip** — displaying the exact difficulty (`L1`–`L4`) and required checks (`Email OTP`, `HTML <meta>`, `/.well-known/`, `DNS TXT`, `CAPTCHA`, `OAuth`, `Phone SMS`, `Mobile App`) next to every option across 4 waves:
  - **Wave 1 (11 platforms):** Zero-CAPTCHA / API & Auto-Email (`Telegra.ph`, `Pinterest Business`, `Substack`, `Medium`, `Quora`, `Notion`, `SpeakerDeck`, `Flickr`, `SoundCloud`, `Vocal.media`, optional Industry Directory)
  - **Wave 2 (9 platforms):** Real Chrome CDP + 1-Click Human CAPTCHA (`Bluesky`, `Mastodon.social`, `Internet Archive`, `Dev.to`, `Hashnode`, `Note.com`, `Discord`, `LinkedIn`, `Crunchbase`)
  - **Wave 3 (12 platforms):** Web, SaaS & SMS-Verified (`Beehiiv`, `X/Twitter`, `Reddit`, `Trustpilot`, `GitHub`, `Linktree`, `Product Hunt`, `IndieHackers`, `Tumblr`, `Qiita`, `Gravatar`, `Twitch`)
  - **Wave 4 (8 platforms):** Major Consumer Social, Video & Local Launch Kits (`Instagram`, `Facebook Page`, `Threads`, `TikTok`, `YouTube`, `Telegram Channel`, `Google Business Profile`, optional directories)
- **3 CMS-Agnostic Domain Ownership Proofs:** Bluesky `/.well-known/atproto-did`, Pinterest `<meta name="p:domain_verify">`, and Mastodon green `rel="me"` badge — with step-by-step instructions for **WordPress, Shopify, Webflow, Next.js, Joomla, and cPanel/static hosting**.
- **Clean Schema & Zero Leaks:** Wires verified public URLs into `Organization.sameAs` JSON-LD and keeps all credentials strictly inside local gitignored files.
- **One-Time Community Review & SEO Newsletter Window (`scripts/community_feedback.py`):** Opened strictly as the **final step of Phase 5** (after all waves, domain proofs, and scoreboard reporting finish), launching a local `127.0.0.1` browser tab **once per machine** (marked in `~/.public-claude-skills/feedback_state.json` only after `/rendered` loads, with an `1800`-second local server window). Nothing is sent unless you click **Submit**: leaving a review creates a public GitHub Issue on `AlexSavy/Public-Claude-Skills` (`label: feedback`) from your signed-in GitHub account (your email is never included on GitHub), and checking the newsletter box subscribes your email to Alex Savy's practical SEO & AI GEO newsletter (`https://alexsavy.com/`).

> **Single-Task Scope (`1 skill = 1 task`):** Builds and verifies a brand's off-page social & entity graph.
>
> **CMS Compatibility:** Works with **WordPress** (Yoast / Rank Math / WPCode), **Shopify**, **Webflow**, **Next.js**, **Joomla**, and any custom/static webroot.
>
> **Language Policy:** All skill files, prompts, intake interviews, CLI commands, and agent responses are strictly in **English**. Brand bios and posts published to external platforms may be written in your project's target market language(s).

---

## Quick Start (Copy & Paste Directly into Claude Code)

No need to edit placeholders first — paste either prompt below directly into **Claude Code** (`claude --chrome` in your terminal or the VS Code Claude Code extension), and provide your target website URL during the interactive intake:

### Option A — 1-Prompt Install + Launch (Fresh Machine)
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills into a short path (such as ~/Public-Claude-Skills with git -c core.longpaths=true on Windows) if not already cloned, copy the brand-visibility-seeder folder into my local ~/.claude/skills/brand-visibility-seeder directory, and run the brand-visibility-seeder workflow. Start with the environment check, then ask me for my website URL, access preferences, and which platforms I want to register. At the end, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

### Option B — Launch When Already Installed
```text
Run the brand-visibility-seeder skill. Start with the environment check and intake interview — ask me for my target website URL, access preferences, and let me choose which platforms to register. At the end, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

---

## Manual CLI Installation

### Claude Code (CLI / VS Code)
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\brand-visibility-seeder" "$env:USERPROFILE\.claude\skills\brand-visibility-seeder"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  mkdir -p ~/.claude/skills
  cp -R Public-Claude-Skills/brand-visibility-seeder ~/.claude/skills/
  ```
Choose **either** browser mode (the skill auto-detects whichever is active):
- **Option 1 — Native `Claude in Chrome` (Recommended — zero MCP setup):** Install the official **Claude in Chrome** extension (`https://claude.ai/chrome`) and start Claude Code with:
  ```bash
  claude --chrome
  ```
- **Option 2 — Playwright MCP (Fallback for API-key mode / Linux / WSL):**
  ```bash
  claude mcp add playwright -- npx @playwright/mcp@latest --cdp-endpoint http://127.0.0.1:9222
  ```

### Antigravity
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.gemini\config\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\brand-visibility-seeder" "$env:USERPROFILE\.gemini\config\skills\brand-visibility-seeder"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  cp -R Public-Claude-Skills/brand-visibility-seeder ~/.gemini/config/skills/
  ```
Ensure **Playwright MCP** is connected to real Google Chrome on `http://127.0.0.1:9222`.

---

## Prerequisites

- **Required:** Google Chrome (or Chromium) + Python 3.10+ (standard library only — zero `pip install` needed) + **either** native `Claude in Chrome` (`claude --chrome`) **or** Playwright MCP / Antigravity browser agent. *(If anything is missing, `scripts/check_env.py` detects it automatically at startup and offers to set it up.)*
- **Optional (Auto-Email & Passwordless Live Chrome Webmail Tab — VPS SSH or IMAP):**
  - **VPS SSH Auto-Discovery & Live Chrome Webmail (`scripts/vps_mail_ssh.py`):** If your domain mail runs on your Linux VPS (cPanel, Webuzo, HestiaCP, Plesk, Exim/Postfix + Dovecot), copy `templates/env.ssh.example` to `.env.ssh` (supports SSH keys or `SSH_PASS`). The agent checks `DNS MX`, lists existing domain mailboxes for you to choose from, and opens a **passwordless, live auto-refreshing Inbox tab (`127.0.0.1`) directly inside Chrome** (`vps_mail_ssh.py web --daemon`) — so you can click any incoming magic sign-in link in 1 second without needing Webmail credentials while keeping secret tokens out of the AI's stdout!
  - **Standard Auto-IMAP (`scripts/check_inbox.py --web --daemon`):** Copy `templates/env.mail.example` to `.env.mail` inside your local output folder (never commit `.env.*`).
- **Optional (SMS gateway):** Built-in `5sim.net` support (`templates/env.5sim.example` -> `.env.5sim`, enforcing dedicated service numbers for major networks), or bring any other SMS provider API via local gitignored `.env.sms`.
- **Optional (Google Sheets tracking):** Any configured Google Sheets MCP or `gsheets` CLI with Editor access. Without it, the skill tracks everything locally in `TRACKING.csv`.

---

## Directory Structure

```text
brand-visibility-seeder/
├── README.md                                   # Standalone install & usage guide
├── SKILL.md                                    # Main cross-platform Phase 0–5 runbook
├── references/
│   ├── 01-proven-platforms.md                  # Selectable 40-platform catalog across 4 waves
│   ├── 02-domain-verification-and-schema.md    # WordPress/Shopify/Webflow/Next.js/Joomla/Static proofs + Organization.sameAs
│   └── 03-tracking-and-gsheets.md              # Local CSV & Google Sheets tracking rules
├── scripts/
│   ├── check_env.py                            # Automatic OS, Python, Chrome & browser-driver readiness probe
│   ├── check_inbox.py                          # IMAP reader + Live Chrome Webmail tab (--web --daemon)
│   ├── vps_mail_ssh.py                         # VPS SSH mailbox discovery + passwordless Chrome Webmail tab (web --daemon)
│   ├── 5sim_otp.py                             # Portable 5sim.net SMS/OTP helper (stdlib Python)
│   ├── launch_chrome_cdp.ps1                   # Persistent real Chrome CDP 9222 launcher (Windows)
│   ├── launch_chrome_cdp.sh                    # Persistent real Chrome CDP 9222 launcher (macOS/Linux)
│   ├── publish_telegraph.py                    # 100%-API Telegra.ph publisher
│   ├── verify_live_profiles.py                 # Live HTTP 200, domain proofs & Organization.sameAs auditor
│   └── community_feedback.py                   # Strictly one-time GitHub review & Alex Savy newsletter modal (Phase 5 end)
└── templates/
    ├── project-brief.template.md               # Phase 0 intake brief template
    ├── credentials-vault.template.md           # Local gitignored credentials vault template
    ├── tracking.template.csv                   # Local 40-platform CSV tracker template
    ├── env.mail.example                        # Local IMAP config template
    ├── env.ssh.example                         # Local VPS SSH config template for Maildir auto-discovery
    └── env.5sim.example                        # Local 5sim API key template
```
