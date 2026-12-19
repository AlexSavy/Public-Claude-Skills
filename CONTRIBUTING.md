# Contributing to `Public-Claude-Skills`

Every skill added to this repository must satisfy all six standards below before merging to `main`.

---

## 1. One Skill = One Task
- Each skill must solve **one well-defined, reusable task** (e.g., auditing page structure for AI citations, OR registering & verifying off-page brand profiles).
- Do not bundle unrelated pipelines (such as content auditing + hosting/DNS setup + social registration) into a single Public skill.

## 2. Standalone Folder with Dedicated `README.md`
- Place each skill in its own top-level kebab-case folder: `<skill-name>/`.
- Required files inside every skill folder:
  - `SKILL.md` (with valid YAML frontmatter: `name`, `description`)
  - `README.md` (standalone guide covering scope, CMS compatibility, prerequisites, Claude Code + Antigravity install, English Quick Start prompt, and directory tree)
- Optional folders: `references/`, `scripts/`, `templates/`.

## 3. CMS-Agnostic Support (WordPress, Shopify, Webflow, Next.js, Joomla, Static)
- Never lock a Public skill to a single framework, a proprietary VPS setup, or a custom template layout.
- Whenever a skill touches web files, `<head>` tags, `.well-known/` files, or JSON-LD schema, document clear steps for **WordPress**, **Shopify / Webflow**, **Next.js / Static Frameworks**, **Joomla**, and **Generic Webroot / cPanel**.

## 4. English-Only Prompts, Commands & Agent Responses
- All `SKILL.md` files, `README.md` files, reference docs, templates, CLI commands, script comments, and **agent responses / intake interviews / reports** MUST be strictly in **English**.
- If a skill produces end-user marketing or website copy for a non-English locale, only the target deliverable text may use that locale — the agent's communication and reports remain in English.

## 5. Cross-Platform & Portable Scripts
- Prefer Python 3 standard library scripts that run cleanly on Windows, macOS, and Linux.
- Never hardcode local machine paths (`C:\Users\...`, `/Users/...`).

## 6. Security & Zero-Secrets Gate
- Never commit API keys, `.env` files, credentials, server IPs, or private client domains.
- Provide `.env.example` templates and ensure `.gitignore` blocks all local secret and output files.
- Verify all Python scripts compile cleanly (`python -m py_compile`) before opening a PR.
