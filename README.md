<div align="center">
  <img src="assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>Single-file Terminal TUI, Vertex AI Compatible Gateway &amp; Hardened Public MCP Server for Gemini Web Agent</p>
  <p>
    <a href="README.md"><strong>English</strong></a> ·
    <a href="docs/README.zh-CN.md">简体中文</a> ·
    <a href="docs/README.zh-TW.md">繁體中文</a> ·
    <a href="docs/README.ja.md">日本語</a> ·
    <a href="docs/README.ko.md">한국어</a> ·
    <a href="docs/README.es.md">Español</a> ·
    <a href="docs/README.fr.md">Français</a> ·
    <a href="docs/README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **One-Prompt Zero-Friction Setup (Recommended)** — Copy the prompt below into **Claude Code, Cursor, Codex, or any local AI agent** to install, authenticate, and expose your hardened Tailscale HTTPS MCP endpoint in one pass:

```text
Set up and verify gagent (including browser cookie sync and the hardened Tailscale Funnel HTTPS MCP gateway) on my machine automatically. Only pause if you need me to copy a browser request once or click a Tailscale authorization link:

1. Install standalone binary: Inside the gagent repository directory, run `./install.sh`, verify `~/.local/bin` is on PATH, and check `gagent --help`.
2. Sync browser session (0600): Check `gagent status`. If not logged in, run `gagent login` (clipboard listener) and ask me to open an authenticated `https://gemini.google.com/agent` tab -> DevTools Network -> right-click any request -> "Copy as cURL". Once synced, lock top defaults via `gagent use -m carbon -e max --feature-mode remy`.
3. Start hardened local MCP HTTP gateway: Run `gagent mcp-http start --daemon --idle-timeout 60` (binds to `127.0.0.1:18088` so it never conflicts with existing services like Caddy on `:8080`).
4. Mount Tailscale Funnel HTTPS 443 stealth route:
   - Check `tailscale status`. Run `gagent mcp-http funnel on` to route only `/<192-bit-secret-path>` over HTTPS 443 (`h2` unbuffered streaming) to `127.0.0.1:18088` while leaving `/` untouched.
   - If Tailscale prints an admin console authorization URL (to enable HTTPS / Funnel ACL), show me the URL to click, then re-run `gagent mcp-http funnel on` and verify with `gagent mcp-http funnel status`.
5. Issue ephemeral token & self-test: Run `gagent mcp-http token --ttl 30m --json`, verify local JSON-RPC `tools/list` connectivity, and print: (1) Public Streamable HTTP MCP URL, (2) 30-minute self-expiring Bearer Token + remote curl test command, and (3) One-line teardown command `tailscale funnel off`.
```

---

<img src="assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Why `gagent`?**

- **True Single-File Distribution** — Ships as a deterministic executable binary (`bin/gagent`) and a pure-ASCII self-contained Bash script (`bin/gagent.sh`). Core transport uses only Python 3 stdlib + system `curl`, locked to **`4 Carbon` + `effort=max` (Deep Think) + `remy` task mode** by default.
- **Full-Screen TUI & Native Copy** — Live `∴ Thinking` tree, `pygments` syntax highlighting, Unicode tables, and mouse-capture disabled by default for instant terminal drag-to-copy (plus `/copy [code|N]` and `0600` `/export`).
- **Zero-ID Web Session Picker & Interactive Cards** — Run `gagent resume` to search and resume all web chats interactively, or pass `c_xxx`, web URLs, or `share.gemini.google` short links. Natively renders `151` multi-question forms, `154` sandbox approval cards (strict human confirmation), and follow-up chips.
- <img src="assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Vertex AI Compatible Gateway** — Exposes `127.0.0.1:18080` for official Python `google-genai` & Node.js `@google/genai` SDK streaming without code changes.
- <img src="assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **Dual-Mode Hardened MCP Server** — Local `stdio` (`gagent mcp-serve`) + 8-layer hardened remote `Streamable HTTP` & `SSE` gateway (`gagent mcp-http`) tailored for Tailscale Funnel HTTPS 443 (`h2`) and Caddy (`flush_interval -1`).

```mermaid
flowchart LR
    Cloud["Remote Agent / Cloud Sandbox"] -- "HTTPS 443 (h2 / SSE)" --> Funnel["Tailscale Funnel (*.ts.net)"]
    Funnel -- "/mcp_<192bit_secret>" --> Guard["gagent mcp-http (127.0.0.1:18088)\nHMAC TTL Token · Fail2Ban · Origin Guard"]
    Guard -- "Detached Worker (0600)" --> BG3["Gemini 4 Carbon (effort=max)"]
```

<img src="assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **4-Step Manual Quickstart**

```bash
# 1. Install single-file binary & sync browser session (Copy as cURL from gemini.google.com/agent)
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy

# 2. Start background hardened HTTP MCP gateway (auto-stops after 60m idle)
gagent mcp-http start --daemon --idle-timeout 60

# 3. Expose stealth path via Tailscale Funnel HTTPS 443 (coexists with existing :8080 Caddy)
gagent mcp-http funnel on          # Or generate Caddyfile block: gagent mcp-http caddy-snippet

# 4. Mint a 30-minute self-expiring token for remote clients (add --scope readonly for read-only)
gagent mcp-http token --ttl 30m

# Close public exposure anytime (domain stays reserved permanently)
tailscale funnel off
```

<img src="assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Daily TUI, CLI & Vertex Gateway**

```bash
gagent                                              # Launch full-screen interactive TUI
gagent resume [keyword]                             # Interactive web chat picker (alias: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # Resume from share link / URL / c_xxx
gagent chat "Review @src/mcp_http.py"               # One-shot CLI (@file inlines local text safely)
gagent chat "Output metrics" --output-format json   # Clean JSON / ndjson output for scripts
gagent gateway start --daemon                       # Start local 127.0.0.1:18080 Vertex AI gateway
```

| TUI Shortcut / Command | Action |
|---|---|
| `Shift+Tab` / `Ctrl+O` | Cycle thinking effort (`auto..max`) / Toggle thinking tree (`expanded/compact/off`) |
| `Ctrl+P` / `/pick` | Open interactive card picker (`151` questionnaires, `154` approvals, follow-ups) |
| `/resume` / `/export` | Search & attach web history / Export session to `0600` Markdown |
| `/copy [code\|N]` / `/mouse` | Copy cleaned response or N-th code block / Toggle mouse wheel capture |
| `Ctrl+G` / `/gw` | Manage built-in Vertex AI compatible gateway |

<img src="assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Local Stdio MCP & 8-Layer Public Security**

- **Local Stdio Config**: `{"mcpServers": {"gagent": {"command": "gagent", "args": ["mcp-serve"]}}}` (7 tools: `gagent_auth_status`, `gagent_conversations_list`, `gagent_conversation_read`, `gagent_task_start`, `gagent_task_status`, `gagent_task_reply`, `gagent_task_cancel`).
- **8-Layer Zero-Trust Public Defense**: (1) **192-bit stealth path** returns zero-body `404` with scrubbed `Server` headers to defeat CT-log scanners; (2) **HMAC-SHA256 TTL/scoped/CIDR tokens** (`gmt1...`) with instant `revoke <jti>`; (3) **Master keys (`gmk_`) banned from URLs** at architecture level; (4) **Built-in Fail2Ban** (5 failures -> 15m IP ban); (5) **Strict Host & browser Origin block** (anti-CSRF / DNS rebinding); (6) **Session-to-token fingerprint binding** & `512 KB` payload cap; (7) **Zero arbitrary local shell channel**, no `@file` expansion in MCP, and mandatory `user_confirmed: true` gate on `154` action cards; (8) **Idle auto-shutdown** + `0600` redacted audit log in `~/.config/gagent/`.
