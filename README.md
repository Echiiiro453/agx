<div align="center">
  <img src="assets/logo.svg" width="84" height="84" alt="gagent logo" />
  <br/>
  <strong>gagent</strong> · <strong>2× Your Antigravity &amp; Gemini Quota</strong>
  <p>Bridge your independent Gemini Web Agent pool (<code>4 Carbon · Deep Think</code>) into Antigravity Subagents, Tailscale HTTPS MCP, Vertex AI SDK &amp; Terminal TUI.</p>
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
> **1-Click AI Setup** — Copy and paste this prompt into **Antigravity, Claude Code, Cursor, or Codex** to install, login, mount the MCP server, and set up Tailscale HTTPS automatically:

```text
Install and configure gagent on my machine so I can 2x my Antigravity / Gemini quota. Pause only when I need to copy a browser cURL once or click a Tailscale link:

1. Run `./install.sh` in the gagent repo and verify `gagent --help`.
2. If `gagent status` is unauthenticated, run `gagent login` and ask me to copy any request ("Copy as cURL") from `https://gemini.google.com/agent` DevTools Network. Then lock `gagent use -m carbon -e max --feature-mode remy`.
3. Register `"gagent": {"command": "gagent", "args": ["mcp-serve"]}` into `~/.gemini/config/mcp_config.json` (merge safely without overwriting my existing MCP servers).
4. If I also need remote HTTPS MCP access via Tailscale: run `gagent mcp-http start --daemon --idle-timeout 60`, run `gagent mcp-http funnel on` (show me any Tailscale auth URL if prompted), mint a test token with `gagent mcp-http token --ttl 30m`, and print the URL + `tailscale funnel off` teardown command.
```

---

<img src="assets/gemini.svg" width="16" height="16" align="absmiddle" /> **How It Doubles (2×) Your Quota**

Your Google account has **two separate quota pools**: your IDE/CLI quota (Antigravity / API) and your **Gemini Web Agent sandbox (`gemini.google.com/agent`)**. `gagent` turns the Web Agent pool into a local & remote MCP server (`4 Carbon`, `effort=max`) so Antigravity can offload heavy architecture, deep research, and code audits to lightweight subagents without burning your primary quota.

<img src="assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Use in Antigravity (MCP + Subagent in 2 Steps)**

1. **Mount MCP** in `~/.gemini/config/mcp_config.json`:

```json
{
  "mcpServers": {
    "gagent": { "command": "gagent", "args": ["mcp-serve"] }
  }
}
```

2. **Delegate via Subagent** — Paste into Antigravity chat (or save to `.agents/rules/gagent-offload.md`):

```markdown
For deep architecture analysis, second-opinion code reviews, or long research tasks:
1. Define a subagent with `define_subagent(Name="carbon-web", EnableMCPTools=True, ...)`.
2. Invoke it with `invoke_subagent(TypeName="carbon-web", Model="flash", ...)` to dispatch the task asynchronously via `gagent_task_start` and poll `gagent_task_status` (if status is `needs_approval`, ask the user before calling `gagent_task_reply(user_confirmed=True)`).
```

<img src="assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **Public HTTPS MCP via Tailscale Funnel (4 Commands)**

```bash
./install.sh && gagent login && gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60   # Local 127.0.0.1:18088 (no conflict with :8080 Caddy)
gagent mcp-http funnel on                          # Mounts /<192-bit-secret> over HTTPS 443 h2
gagent mcp-http token --ttl 30m                    # Issues 30m self-expiring Bearer token (off: tailscale funnel off)
```

> Remote Antigravity / Streamable HTTP config (enable `--allow-query-token` first):
> `{"mcpServers": {"gagent-remote": {"url": "https://<device.tailnet.ts.net>/<secret>/mcp?token=<gmt1_ttl_token>"}}}`

<img src="assets/vertex.svg" width="16" height="16" align="absmiddle" /> **Terminal TUI, CLI & Vertex AI SDK Gateway**

```bash
gagent                                              # Full-screen TUI (drag-to-copy enabled, pygments code highlight)
gagent resume [keyword]                             # Search & resume any web chat without IDs (alias: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # Continue from share short link / URL / c_xxx
gagent chat "Audit @src/mcp_http.py"                # One-shot CLI (@file inlines local text; --output-format json)
gagent gateway start --daemon                       # Local 127.0.0.1:18080 Vertex AI gateway for google-genai SDK
```

| TUI Key / Command | Function |
|---|---|
| `Shift+Tab` / `Ctrl+O` | Cycle effort (`auto..max`) / Toggle `∴ Thinking` tree (`expanded/compact/off`) |
| `Ctrl+P` / `/pick` / `/resume` | Answer `151` forms & `154` cards / Search & switch web conversations |
| `/copy [code\|N]` / `/export` | Copy cleaned reply or N-th code block / Export `0600` Markdown |

**Zero-Trust Public Security**

| Protection | Guarantee |
|---|---|
| **192-bit Stealth Path** | Unmatched paths return zero-body `404` with scrubbed `Server` headers (invisible to CT scanners) |
| **HMAC Scoped TTL Tokens** | `gmt1` tokens auto-expire, bind to `readonly` or client `CIDR`, support `revoke <jti>`, and ban master keys in URLs |
| **Fail2Ban & Origin Guard** | 5 failures ban IP for 15m; cross-origin browser `Origin` headers blocked (`403`) against CSRF / DNS rebinding |
| **No Arbitrary Shell & `0600`** | Zero local shell execution tools, no `@file` expansion in MCP, human `user_confirmed: true` gate on `154` cards, 60m idle auto-stop, and `0600` storage in `~/.config/gagent/` |
