<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>Einzeldatei-Terminal-TUI, Vertex-AI-kompatibles Gateway &amp; gehärteter öffentlicher MCP-Server für Gemini Web Agent</p>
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
> **Automatische Ein-Prompt-Einrichtung (Empfohlen)** — Kopieren Sie diesen Prompt in **Claude Code, Cursor, Codex oder einen lokalen KI-Agenten**, um Installation, Browser-Login und den gehärteten Tailscale-Funnel-MCP-Endpunkt in einem Durchgang einzurichten:

```text
Richte gagent (inklusive Browser-Cookie-Synchronisierung und gehärtetem Tailscale-Funnel-HTTPS-MCP-Gateway) automatisch auf meinem System ein und verifiziere alles. Pausiere nur, wenn ich einmalig einen Browser-Request kopieren oder einen Tailscale-Autorisierungslink anklicken muss:

1. Einzeldatei-Binary installieren: Führe im gagent-Repository `./install.sh` aus, prüfe `~/.local/bin` im PATH und teste `gagent --help`.
2. Browser-Sitzung synchronisieren (0600): Falls `gagent status` nicht eingeloggt meldet, starte `gagent login` (Zwischenablage-Listener) und bitte mich, in `https://gemini.google.com/agent` -> DevTools Network -> Rechtsklick -> "Copy as cURL" auszuführen. Setze danach `gagent use -m carbon -e max --feature-mode remy`.
3. Gehärtetes lokales MCP-HTTP-Gateway starten: Führe `gagent mcp-http start --daemon --idle-timeout 60` aus (bindet an `127.0.0.1:18088`, kein Konflikt mit bestehenden Diensten wie Caddy auf `:8080`).
4. Stealth-Pfad über Tailscale Funnel HTTPS 443 freigeben:
   - Prüfe `tailscale status` und führe `gagent mcp-http funnel on` aus, um nur `/<192-Bit-Geheimpfad>` per HTTPS 443 (`h2` ungepuffert) auf `127.0.0.1:18088` zu routen.
   - Falls Tailscale eine Aktivierungs-URL ausgibt, zeige sie mir zum Anklicken und wiederhole danach `gagent mcp-http funnel on` sowie `gagent mcp-http funnel status`.
5. Kurzlebiges Token & Selbsttest: Führe `gagent mcp-http token --ttl 30m --json` aus, teste lokal `tools/list` per JSON-RPC und gib übersichtlich aus: (1) öffentliche Streamable-HTTP-MCP-URL, (2) 30-Minuten-Bearer-Token inkl. curl-Testbefehl und (3) Abschaltbefehl `tailscale funnel off`.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Kernfunktionen**

- **Echte Einzeldatei-Auslieferung** — Reproduzierbares Binary (`bin/gagent`) sowie reines ASCII-Bash-Skript (`bin/gagent.sh`); benötigt nur Python-3-Standardbibliothek und `curl`, standardmäßig auf **`4 Carbon` + `effort=max` (Deep Think) + `remy`** voreingestellt.
- **Vollbild-TUI & direktes Kopieren** — Live-`∴ Thinking`-Baum, `pygments`-Syntax-Highlighting und standardmäßig deaktivierte Maus-Erfassung für direktes Markieren & Kopieren im Terminal (plus `/copy [code|N]` und `0600` `/export`).
- **Web-Verlaufswähler & interaktive Karten** — `gagent resume` durchsucht alle Web-Chats ohne manuelle ID; unterstützt `c_xxx`, Web-URLs, `share.gemini.google`-Kurzlinks, `151`-Fragebögen, `154`-Freigabekarten und Folgefragen.
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Vertex-AI-kompatibles Gateway** — Lokaler Endpunkt auf `127.0.0.1:18080` für die offiziellen `google-genai` (Python) und `@google/genai` (Node.js) SDKs.
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **Gehärteter Dual-Mode-MCP-Server** — Lokales `stdio` (`mcp-serve`) + 8-fach abgesichertes Remote-`Streamable HTTP`/`SSE`-Gateway (`mcp-http`) für Tailscale Funnel HTTPS 443 (`h2`) und Caddy.

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **Manueller Schnellstart (4 Schritte)**

```bash
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60
gagent mcp-http funnel on && gagent mcp-http token --ttl 30m
# Öffentlichen Zugang jederzeit schließen: tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **TUI- & CLI-Kurzreferenz**

```bash
gagent                                              # Vollbild-TUI starten
gagent resume [Suchbegriff]                         # Web-Chat-Auswahl öffnen (Alias: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # Geteilten Link / URL / c_xxx fortsetzen
gagent chat "Prüfe @src/mcp_http.py"                # Einzelabfrage (@file bettet lokale Textdatei ein)
gagent chat "Metriken" --output-format json         # Saubere JSON- / ndjson-Ausgabe
gagent gateway start --daemon                       # Lokales Vertex-AI-Gateway auf 127.0.0.1:18080 starten
```

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **8-Schichten-Zero-Trust-Sicherheit**

192-Bit-Stealth-Pfad (leeres `404` ohne Server-Banner gegen CT-Log-Scanner), zeit-/scope-/CIDR-gebundene HMAC-SHA256-Tokens inkl. `revoke <jti>`, Master-Key-Verbot in URLs, integriertes Fail2Ban (5 Fehlversuche -> 15 Min. IP-Sperre), strikte `Host`-/`Origin`-Prüfung gegen CSRF & DNS-Rebinding, Session-Token-Fingerprint-Bindung, kein beliebiger lokaler Shell-Kanal (`user_confirmed: true`-Pflicht bei `154`-Karten) sowie Idle-Auto-Shutdown und `0600`-Audit-Log unter `~/.config/gagent/`.
