# Public Claude & Antigravity Skills (`Public-Claude-Skills`)

A curated collection of **universal, CMS-agnostic, single-task AI agent skills** for **Claude Code** and **Antigravity** (Windows, macOS, and Linux).

Every skill in this repository follows four core principles:
1. **`1 Skill = 1 Task`:** Focused, modular workflows — never bloated all-in-one pipelines.
2. **CMS-Agnostic:** Works seamlessly across **WordPress**, **Shopify**, **Webflow**, **Next.js**, **Joomla**, and plain HTML/Markdown websites.
3. **Standalone Folder + Dedicated `README.md`:** Copy any single top-level folder and start using it immediately.
4. **English-Only Operations:** All `SKILL.md` instructions, prompts, CLI commands, scripts, and agent responses are strictly in **English**.

---

## Skills Catalog

| Skill Folder | Single Task | CMS Compatibility | Guide |
| :--- | :--- | :--- | :--- |
| [`agent-readiness-auditor/`](./agent-readiness-auditor/) | 100% deterministic Auto-from-URL AI Agent Readiness Audit (`100` checks across 8 layers + visible desktop Google Chrome CDP: 58 AI bots, RFC 9309 `robots.txt`, WAF HTTP-200 challenge stability, Token Cost, 5-layer JSON-LD, Browser Accessibility Tree & WebMCP, MCP/A2A/ARD/OAuth/UCP protocols, AEO/Zipf citability, and 8-surface Prompt-Injection / `U+E0000` / Secret-Leak safety) + self-hosted Web UI, REST API & Streamable HTTP MCP server (`100%` Read-Only) | WordPress, Shopify, Webflow, Next.js, Hugo, Joomla, SaaS/Custom | [README](./agent-readiness-auditor/README.md) |
| [`brand-visibility-seeder/`](./brand-visibility-seeder/) | Build a verified off-page brand entity graph across up to 40 selectable platforms + domain ownership proofs + `Organization.sameAs` JSON-LD | WordPress, Shopify, Webflow, Next.js, Joomla, cPanel/Static | [README](./brand-visibility-seeder/README.md) |
| [`pre-launch-site-auditor/`](./pre-launch-site-auditor/) | Final pre-production Release Gate (`GO / CONDITIONAL GO / NO-GO`) with automatic visible Google Chrome CDP inspection across 12 sections & 97 checks (technical, mobile/Safari UX, owner-confirmed live form delivery, Anti-AI forensics, SEO/Schema, EXIF/C2PA, DNS/SSL/email DNS & Chrome Console/A11y) — never modifies site files, settings, DNS, or media (the only data it sends is one labeled test per form, and only with your permission) | WordPress, Shopify, Webflow, Next.js, Joomla, Custom/Static | [README](./pre-launch-site-auditor/README.md) |

---

## One-Click Launch in Claude Code (Copy & Paste)

Start **Claude Code** (`claude --chrome` in your terminal or the VS Code Claude Code extension), then copy and paste the prompt for the skill you want — no placeholders to edit upfront (the agent installs the skill, checks your setup, and asks for your website URL interactively):

### Launch `agent-readiness-auditor`
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills into a short path (such as ~/Public-Claude-Skills with git -c core.longpaths=true on Windows) if not already cloned, copy the agent-readiness-auditor folder into my local ~/.claude/skills/agent-readiness-auditor directory, and run the agent-readiness-auditor workflow. Start with the environment check, then ask me for the website URL I want to audit (and whether I want Fast Mode or Full Mode or a competitor benchmark). After delivering the 100-check scorecard, Markdown audit report, and developer fix specification, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

### Launch `brand-visibility-seeder`
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills into a short path (such as ~/Public-Claude-Skills with git -c core.longpaths=true on Windows) if not already cloned, copy the brand-visibility-seeder folder into my local ~/.claude/skills/brand-visibility-seeder directory, and run the brand-visibility-seeder workflow. Start with the environment check, then ask me for my website URL, access preferences, and which platforms I want to register. At the end, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

### Launch `pre-launch-site-auditor`
```text
Clone https://github.com/AlexSavy/Public-Claude-Skills into a short path (such as ~/Public-Claude-Skills with git -c core.longpaths=true on Windows) if not already cloned, copy the pre-launch-site-auditor folder into my local ~/.claude/skills/pre-launch-site-auditor directory, and run the pre-launch-site-auditor workflow. Start with the environment check, then ask me for the staging or production website URL I want to verify in Google Chrome before going live. Find every form on the site, ask my permission once, send one uniquely coded test from each form, then ask me whether each one arrived. After the audit, open the skill's one-time feedback window (optional review and newsletter; nothing is sent unless I click submit).
```

---

## Manual CLI Installation

Clone the repository once, then copy whichever individual skill folder you need:

### Claude Code
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\<skill-name>" "$env:USERPROFILE\.claude\skills\<skill-name>"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  mkdir -p ~/.claude/skills
  cp -R Public-Claude-Skills/<skill-name> ~/.claude/skills/
  ```
*(Or copy into `<your-project>/.claude/skills/<skill-name>/` for per-project scope.)*

### Antigravity
- **Windows (PowerShell):**
  ```powershell
  git clone -c core.longpaths=true https://github.com/AlexSavy/Public-Claude-Skills.git "$env:USERPROFILE\Public-Claude-Skills"
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.gemini\config\skills" | Out-Null
  Copy-Item -Recurse -Force "$env:USERPROFILE\Public-Claude-Skills\<skill-name>" "$env:USERPROFILE\.gemini\config\skills\<skill-name>"
  ```
- **macOS / Linux:**
  ```bash
  git clone https://github.com/AlexSavy/Public-Claude-Skills.git
  cp -R Public-Claude-Skills/<skill-name> ~/.gemini/config/skills/
  ```
*(Or copy into `<your-project>/.agents/skills/<skill-name>/` for per-project scope.)*

---

## Contributing & Standards

Want to add a new skill? Every contribution must follow [`CONTRIBUTING.md`](./CONTRIBUTING.md) (`1 skill = 1 task`, CMS-agnostic support for WordPress/Shopify/Webflow/Next.js/Joomla/static, standalone folder with its own `README.md`, 100% English prompts/commands/agent responses, and zero secrets).
