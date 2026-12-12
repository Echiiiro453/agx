<div align="center">
  <img src="../assets/logo.svg" width="84" height="84" alt="gagent logo" />
  <br/>
  <strong>gagent</strong> · <strong>Verdoppeln (2×) Sie Ihr Antigravity- &amp; Gemini-Kontingent</strong>
  <p>Verbinden Sie Ihren unabhängigen Gemini-Web-Agent-Pool (<code>4 Carbon · Deep Think</code>) mit Antigravity-Subagents, Tailscale-HTTPS-MCP, Vertex-AI-SDK &amp; Terminal-TUI.</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.zh-TW.md">繁體中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md"><strong>Deutsch</strong></a>
  </p>
</div>

---

> [!TIP]
> **1-Klick-KI-Setup** — Kopieren Sie diesen Prompt in **Antigravity, Claude Code, Cursor oder Codex**, um Installation, Login, MCP-Einbindung und Tailscale automatisch einzurichten:

```text
Installiere und konfiguriere gagent auf meinem System, um mein Antigravity- / Gemini-Kontingent zu verdoppeln (pausiere nur, wenn ich einen Browser-cURL kopieren oder einen Tailscale-Link anklicken muss):

1. Führe `./install.sh` im gagent-Repository aus und prüfe `gagent --help`.
2. Falls `gagent status` nicht eingeloggt ist, starte `gagent login` und bitte mich um "Copy as cURL" in `https://gemini.google.com/agent` (DevTools Network). Setze danach `gagent use -m carbon -e max --feature-mode remy`.
3. Trage `"gagent": {"command": "gagent", "args": ["mcp-serve"]}` sicher in `~/.gemini/config/mcp_config.json` ein, ohne bestehende MCP-Server zu überschreiben.
4. Optional für Remote-HTTPS-MCP via Tailscale: starte `gagent mcp-http start --daemon --idle-timeout 60` und `gagent mcp-http funnel on`, erstelle ein Token per `gagent mcp-http token --ttl 30m` und gib die URL samt `tailscale funnel off` aus.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Wie verdoppelt (2×) es Ihr Kontingent?**

Ihr Google-Konto besitzt **zwei getrennte Kontingent-Pools**: das IDE/CLI-Kontingent (Antigravity / API) und die **Gemini-Web-Agent-Sandbox (`gemini.google.com/agent`)**. `gagent` stellt `4 Carbon (effort=max)` als MCP-Server bereit, sodass Antigravity komplexe Architekturanalysen und Code-Audits über schlanke `flash`-Subagents auslagert, ohne Ihr Hauptkontingent zu verbrauchen.

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Einsatz in Antigravity (MCP + Subagent in 2 Schritten)**

1. **MCP einbinden** in `~/.gemini/config/mcp_config.json`:

```json
{
  "mcpServers": {
    "gagent": { "command": "gagent", "args": ["mcp-serve"] }
  }
}
```

2. **Per Subagent delegieren** (in den Chat einfügen oder unter `.agents/rules/gagent-offload.md` speichern):

```markdown
Für tiefe Architekturanalysen, unabhängige Code-Reviews oder lange Recherchen:
1. Definiere einen Subagent per `define_subagent(Name="carbon-web", EnableMCPTools=True, ...)`.
2. Starte ihn mit `invoke_subagent(TypeName="carbon-web", Model="flash", ...)` und delegiere asynchron über `gagent_task_start` sowie `gagent_task_status` (bei `needs_approval` vor `gagent_task_reply(user_confirmed=True)` den Nutzer fragen).
```

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **Gehärtetes HTTPS-MCP via Tailscale Funnel (4 Befehle)**

```bash
./install.sh && gagent login && gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60   # 127.0.0.1:18088 (kein Konflikt mit :8080 Caddy)
gagent mcp-http funnel on                          # Gibt nur /<192-Bit-Geheimpfad> über HTTPS 443 h2 frei
gagent mcp-http token --ttl 30m                    # 30-Minuten-Token erstellen (stoppen: tailscale funnel off)
```

<img src="../assets/vertex.svg" width="16" height="16" align="absmiddle" /> **TUI, CLI & Zero-Trust-Schutz**

```bash
gagent                                              # Vollbild-TUI (direktes Markieren/Kopieren + pygments)
gagent resume [Suchwort]                            # Alle Web-Chats ohne ID suchen & fortsetzen (Alias: gagent -r)
gagent chat "Prüfe @src/mcp_http.py"                # Direkt-CLI (@file bettet Text ein; --output-format json)
gagent gateway start --daemon                       # Lokales 127.0.0.1:18080 Vertex-AI-Gateway
```

| Schutzschicht | Garantie |
|---|---|
| **192-Bit-Stealth-Pfad** | Falsche Pfade liefern leeres `404` ohne `Server`-Header (unsichtbar für CT-Scanner) |
| **HMAC-TTL-Tokens** | `gmt1`-Tokens laufen automatisch ab (`readonly`/`CIDR`, `revoke <jti>`); Master-Keys in URLs verboten |
| **Fail2Ban & Origin-Schutz** | 5 Fehlversuche sperren IP für 15 Min.; Browser-`Origin` wird mit `403` gegen CSRF/DNS-Rebinding blockiert |
| **Keine lokale Shell & `0600`** | Kein beliebiger Shell-Kanal, kein `@file` im MCP, Bestätigungspflicht bei `154`, Auto-Stop nach 60m Leerlauf und `0600` in `~/.config/gagent/` |
