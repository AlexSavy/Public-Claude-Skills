# 58 AI Bots Registry (4 Policy Classes) & Machine Discovery Protocols (`v3.0`)

This reference documents the **58 AI crawlers, real-time user-query fetchers, and autonomous browser agents** evaluated deterministically by `scripts/engine/bots.py`, alongside the *Discover-Then-Validate* protocol rules enforced by `scripts/engine/protocols.py`.

---

## 1. The 4 Policy Classes of AI Bots (`58` Tokens)

Never block all `"AI bots"` indiscriminately. Blocking **Class C (`training`)** opts out of foundation-model training **without** reducing live AI search citations (`RESTRICTED` = `0` score penalty), whereas blocking **Class A (`search`)** or **Class B (`user_query`)** fails Gate `R03` (`Level 0: Turned Away`) and removes your domain from ChatGPT Search, Claude, Perplexity, Google AI Overviews, and Copilot.

### Class A — Search & Answer Engine Indexers (`16` bots — MUST ALLOW on `/`)
`Googlebot`, `Google-CloudVertexBot`, `Bingbot`, `AzureAI-SearchBot`, `Bravebot`, `OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`, `Applebot`, `Amzn-SearchBot`, `meta-webindexer`, `xAI-Grok`, `Grok-DeepSearch`, `YouBot`, `ExaSearchBot`, `ShapBot`

### Class B — Real-Time User-Query Fetchers & Browser Action Agents (`14` bots — MUST ALLOW)
`ChatGPT-User`, `Claude-User`, `Claude-Web`, `Perplexity-User`, `Google-Agent`, `GoogleAgent-Mariner`, `Gemini-Deep-Research`, `MistralAI-User`, `DuckAssistBot`, `meta-externalfetcher`, `NovaAct`, `Manus-User`, `ExaUser`, `Shap-User`

### Class C — Model Training Crawlers (`19` bots — Policy Choice: Allow or `RESTRICTED`)
`GPTBot`, `ClaudeBot`, `anthropic-ai`, `Google-Extended`, `CloudVertexBot`, `Applebot-Extended`, `CCBot`, `Meta-ExternalAgent`, `FacebookBot`, `Amazonbot`, `GrokBot`, `DeepSeekBot`, `cohere-ai`, `cohere-training-data-crawler`, `Ai2Bot`, `Ai2Bot-Dolma`, `Diffbot`, `FirecrawlAgent`, `__usage_ai-training`

### Class D — Aggressive / Commercial Scrapers (`9` bots — Recommended Block)
`Bytespider`, `TikTokSpider`, `PanguBot`, `PetalBot`, `omgili`, `omgilibot`, `Webzio-Extended`, `Timpibot`, `Brightbot`

---

## 2. Deterministic Protocol Validation Rules (*Discover-Then-Validate*)

1. **`/llms.txt` (`F13`, `F14`) & `/llms-full.txt` (`D10`):**
   - Must return `HTTP 200` with `text/plain` or `text/markdown` (never SPA `text/html` catch-all), `< 100 KB` for `llms.txt`, starting with `# Site Title`, optional `> Summary`, and `## Section` Markdown link lists.
   - Sampled outbound URLs inside `/llms.txt` are fetched with `max_redirects=0` to verify direct `HTTP 200` responses without `301` chains or `404` dead ends.
2. **Markdown Content Negotiation (`D08`) & `.md` Mirrors (`D09`):**
   - When `GET <url>` with `Accept: text/markdown` returns `Content-Type: text/markdown`, the response **MUST** include `Vary: Accept` (preventing CDN cache poisoning for human browsers), must not contain `<!DOCTYPE html>`, and must not contain self-referential `"request the markdown version"` recursion banners.
3. **HTTP `Link:` Discovery Headers (`F15`, RFC 8288):**
   - Every target advertised in HTTP `Link:` headers (`rel="describedby"`, `api-catalog`, `service-desc`, `https://api.w.org/`) is probed live and must return `HTTP < 400`.
4. **WebMCP Browser Tools (`P09` — W3C Web Model Context Protocol):**
   - Declarative HTML forms expose callable tools via `<form toolname="..." tooldescription="...">` (both attributes must be non-empty).
   - Imperative tools registered via `navigator.modelContext.registerTool(...)` are captured at runtime by `cdp_agent_view.py`'s preload hook.
5. **MCP Server Card & `/mcp` Endpoint (`P03`):**
   - Validates `/.well-known/mcp/server-card.json` (`serverInfo`, `tools`, `annotations`) and sends a safe, signed-out `POST /mcp` JSON-RPC 2.0 `initialize` request verifying a valid JSON-RPC response or `401` with `WWW-Authenticate: Bearer`.
6. **API, Agent, Auth & Commerce Manifests (`P01–P12`, `T03–T04`):**
   - Validates `/.well-known/api-catalog` (RFC 9727 `linkset`), `/openapi.json`, `/.well-known/agent-card.json` (A2A), `/.well-known/agent-skills/index.json`, `/auth.md`, `/.well-known/ard.json`, `/.well-known/oauth-authorization-server` & `oauth-protected-resource` (`PKCE S256`), `/.well-known/security.txt` (RFC 9116 `Contact:`), `/.well-known/ucp` (`version`, `services`, `payment_handlers`), and `/.well-known/acp.json`.
