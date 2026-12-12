<div align="center">
  <img src="../assets/logo.svg" width="84" height="84" alt="gagent logo" />
  <br/>
  <strong>gagent</strong> · <strong>Duplica (2×) tu cuota de Antigravity y Gemini</strong>
  <p>Conecta tu grupo independiente de Gemini Web Agent (<code>4 Carbon · Deep Think</code>) con Subagents de Antigravity, MCP HTTPS en Tailscale, Vertex AI SDK y TUI de terminal.</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.zh-TW.md">繁體中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md"><strong>Español</strong></a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **Configuración IA en 1 clic** — Copia este prompt en **Antigravity, Claude Code, Cursor o Codex** para instalar, autenticar, registrar el servidor MCP y configurar Tailscale automáticamente:

```text
Instala y configura gagent en mi equipo para duplicar mi cuota de Antigravity / Gemini (pausa solo si debo copiar un cURL del navegador o hacer clic en un enlace de Tailscale):

1. Ejecuta `./install.sh` en el repositorio gagent y comprueba `gagent --help`.
2. Si `gagent status` no tiene sesión, lanza `gagent login` y pídeme hacer "Copy as cURL" en `https://gemini.google.com/agent` (DevTools Network). Luego fija `gagent use -m carbon -e max --feature-mode remy`.
3. Añade `"gagent": {"command": "gagent", "args": ["mcp-serve"]}` en `~/.gemini/config/mcp_config.json` conservando mis servidores MCP existentes.
4. Si también necesito acceso MCP HTTPS remoto por Tailscale: ejecuta `gagent mcp-http start --daemon --idle-timeout 60` y `gagent mcp-http funnel on`, genera un token con `gagent mcp-http token --ttl 30m` e imprime la URL junto con `tailscale funnel off`.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **¿Cómo duplica (2×) tu cuota?**

Tu cuenta Google tiene **dos cuotas independientes**: la de IDE/CLI (Antigravity / API) y el **sandbox de Gemini Web Agent (`gemini.google.com/agent`)**. `gagent` expone `4 Carbon (effort=max)` como servidor MCP para que Antigravity delegue arquitectura pesada, auditorías e investigación a subagentes ligeros `flash` sin gastar tu cuota principal.

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Usar en Antigravity (MCP + Subagent en 2 pasos)**

1. **Montar MCP** en `~/.gemini/config/mcp_config.json`:

```json
{
  "mcpServers": {
    "gagent": { "command": "gagent", "args": ["mcp-serve"] }
  }
}
```

2. **Delegar mediante Subagent** (pegar en el chat o guardar en `.agents/rules/gagent-offload.md`):

```markdown
Para análisis profundo de arquitectura, auditoría de código o investigación extensa:
1. Define un subagente con `define_subagent(Name="carbon-web", EnableMCPTools=True, ...)`.
2. Invócalo con `invoke_subagent(TypeName="carbon-web", Model="flash", ...)` usando `gagent_task_start` y `gagent_task_status` (si devuelve `needs_approval`, pide confirmación al usuario antes de `gagent_task_reply(user_confirmed=True)`).
```

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **MCP HTTPS blindado con Tailscale Funnel (4 comandos)**

```bash
./install.sh && gagent login && gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60   # 127.0.0.1:18088 (sin conflicto con :8080 Caddy)
gagent mcp-http funnel on                          # Expone solo /<secreto-192bit> por HTTPS 443 h2
gagent mcp-http token --ttl 30m                    # Token temporal de 30m (cerrar: tailscale funnel off)
```

<img src="../assets/vertex.svg" width="16" height="16" align="absmiddle" /> **TUI, CLI y Defensa Zero-Trust**

```bash
gagent                                              # TUI a pantalla completa (arrastrar para copiar + pygments)
gagent resume [filtro]                              # Buscar y retomar cualquier chat web (alias: gagent -r)
gagent chat "Revisa @src/mcp_http.py"               # CLI directo (@file adjunta texto; --output-format json)
gagent gateway start --daemon                       # Pasarela local 127.0.0.1:18080 compatible con Vertex AI
```

| Capa | Garantía |
|---|---|
| **Ruta oculta 192-bit** | Rutas no válidas devuelven `404` vacío sin cabecera `Server` (invisible ante escáneres CT) |
| **Tokens HMAC con TTL** | Tokens `gmt1` autoexpirables con `readonly`/`CIDR` y `revoke <jti>`; clave maestra prohibida en URLs |
| **Fail2Ban y Origin** | 5 fallos bloquean la IP 15 min; bloqueo `403` de `Origin` cruzado contra CSRF y DNS rebinding |
| **Sin Shell local y `0600`** | Cero herramientas de shell arbitrario, sin `@file` en MCP, confirmación humana en `154`, apagado tras 60m inactivo y `0600` en `~/.config/gagent/` |
