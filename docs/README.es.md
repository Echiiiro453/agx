<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>TUI de terminal en un solo archivo, pasarela compatible con Vertex AI y servidor MCP público blindado para Gemini Web Agent</p>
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
> **Configuración automática con un solo Prompt (Recomendado)** — Copia el siguiente prompt en **Claude Code, Cursor, Codex o cualquier agente de IA local** para instalar, sincronizar la sesión y exponer tu endpoint MCP blindado por Tailscale HTTPS de una sola vez:

```text
Configura y verifica automáticamente gagent (incluyendo la sincronización de cookies del navegador y la pasarela MCP blindada con Tailscale Funnel HTTPS) en mi equipo. Detente únicamente si necesitas que copie una petición del navegador o que haga clic en un enlace de autorización de Tailscale:

1. Instalar el binario único: En la raíz del repositorio gagent ejecuta `./install.sh`, verifica que `~/.local/bin` esté en el PATH y comprueba `gagent --help`.
2. Sincronizar sesión (0600): Si `gagent status` indica que no hay sesión, ejecuta `gagent login` (escucha el portapapeles) y pídeme abrir `https://gemini.google.com/agent` -> DevTools Network -> clic derecho -> "Copy as cURL". Una vez sincronizado, fija la configuración máxima con `gagent use -m carbon -e max --feature-mode remy`.
3. Iniciar la pasarela MCP HTTP local blindada: Ejecuta `gagent mcp-http start --daemon --idle-timeout 60` (escucha en `127.0.0.1:18088`, sin conflictos con Caddy u otros servicios en `:8080`).
4. Montar ruta oculta en Tailscale Funnel HTTPS 443:
   - Comprueba `tailscale status` y ejecuta `gagent mcp-http funnel on` para enrutar solo `/<ruta-secreta-192bit>` por HTTPS 443 (`h2` sin búfer) hacia `127.0.0.1:18088`.
   - Si Tailscale muestra una URL de autorización para activar HTTPS / Funnel, muéstramela para hacer clic y vuelve a ejecutar `gagent mcp-http funnel on` y `gagent mcp-http funnel status`.
5. Emitir token temporal y autodiagnóstico: Ejecuta `gagent mcp-http token --ttl 30m --json`, verifica `tools/list` por JSON-RPC local e imprime: (1) URL pública Streamable HTTP MCP, (2) Bearer Token temporal de 30 minutos y comando curl de prueba, y (3) Comando de cierre instantáneo `tailscale funnel off`.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Características principales**

- **Distribución en un solo archivo** — Binario ejecutable determinista (`bin/gagent`) y script Bash autocontenido en ASCII puro (`bin/gagent.sh`). Solo requiere la librería estándar de Python 3 y `curl`, configurado por defecto en **`4 Carbon` + `effort=max` (Deep Think) + modo `remy`**.
- **TUI a pantalla completa y copia nativa** — Árbol `∴ Thinking` en vivo, resaltado `pygments` y captura de ratón desactivada por defecto para seleccionar y copiar directamente (además de `/copy [code|N]` y `/export` con permisos `0600`).
- **Selector de historial web y tarjetas interactivas** — `gagent resume` busca y retoma cualquier chat web sin buscar IDs; acepta `c_xxx`, URLs y enlaces `share.gemini.google`, compatible con cuestionarios `151`, tarjetas de confirmación `154` y sugerencias.
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Pasarela compatible con Vertex AI** — Expone `127.0.0.1:18080` para los SDK oficiales `google-genai` (Python) y `@google/genai` (Node.js) sin cambiar código.
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **Servidor MCP dual blindado** — `stdio` local (`mcp-serve`) + pasarela remota `Streamable HTTP` y `SSE` (`mcp-http`) con 8 capas Zero-Trust para Tailscale Funnel HTTPS 443 (`h2`) y Caddy.

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **Inicio rápido manual (4 pasos)**

```bash
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60
gagent mcp-http funnel on && gagent mcp-http token --ttl 30m
# Cerrar exposición pública en cualquier momento: tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Comandos diarios TUI y CLI**

```bash
gagent                                              # Abrir TUI a pantalla completa
gagent resume [filtro]                              # Selector interactivo de chats web (alias: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # Continuar enlace compartido / URL / c_xxx
gagent chat "Revisa @src/mcp_http.py"               # Consulta directa (@file adjunta texto local)
gagent chat "Métricas" --output-format json         # Salida JSON / ndjson limpia
gagent gateway start --daemon                       # Iniciar pasarela Vertex AI en 127.0.0.1:18080
```

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Seguridad pública de 8 capas**

Ruta oculta de 192 bits (`404` vacío ante escáneres CT), tokens HMAC-SHA256 con TTL/alcance/CIDR y revocación `revoke <jti>`, prohibición de clave maestra en URLs, Fail2Ban integrado (5 fallos -> bloqueo IP 15 min), validación estricta de `Host` y bloqueo de `Origin` cruzado, sesiones vinculadas a la huella del token, cero canales de shell arbitrario (`user_confirmed: true` obligatorio en tarjetas `154`) y apagado automático por inactividad con auditoría `0600` en `~/.config/gagent/`.
