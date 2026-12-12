<div align="center">
  <img src="../assets/logo.svg" width="84" height="84" alt="gagent logo" />
  <br/>
  <strong>gagent</strong> · <strong>Doublez (2×) votre quota Antigravity &amp; Gemini</strong>
  <p>Reliez votre pool indépendant Gemini Web Agent (<code>4 Carbon · Deep Think</code>) aux Subagents Antigravity, au MCP HTTPS Tailscale, au SDK Vertex AI et au TUI terminal.</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.zh-TW.md">繁體中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md"><strong>Français</strong></a> ·
    <a href="README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **Installation IA en 1 clic** — Copiez ce prompt dans **Antigravity, Claude Code, Cursor ou Codex** pour installer, connecter, enregistrer le MCP et configurer Tailscale automatiquement :

```text
Installe et configure gagent sur ma machine afin de doubler mon quota Antigravity / Gemini (pause uniquement si je dois copier un cURL navigateur ou cliquer sur un lien Tailscale) :

1. Exécute `./install.sh` dans le dépôt gagent et vérifie `gagent --help`.
2. Si `gagent status` est déconnecté, lance `gagent login` et invite-moi à faire "Copy as cURL" depuis `https://gemini.google.com/agent` (DevTools Network). Verrouille ensuite `gagent use -m carbon -e max --feature-mode remy`.
3. Ajoute `"gagent": {"command": "gagent", "args": ["mcp-serve"]}` dans `~/.gemini/config/mcp_config.json` sans écraser mes serveurs MCP existants.
4. Pour activer aussi le MCP HTTPS distant via Tailscale : lance `gagent mcp-http start --daemon --idle-timeout 60` et `gagent mcp-http funnel on`, génère un jeton `gagent mcp-http token --ttl 30m` et affiche l'URL ainsi que `tailscale funnel off`.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Comment cela double (2×) votre quota ?**

Votre compte Google dispose de **deux quotas distincts** : le quota IDE/CLI (Antigravity / API) et le **sandbox Gemini Web Agent (`gemini.google.com/agent`)**. `gagent` expose le pool web `4 Carbon (effort=max)` en serveur MCP afin qu'Antigravity délègue l'architecture lourde et les audits de code à des sous-agents `flash` légers sans consommer votre quota principal.

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Intégration Antigravity (MCP + Subagent en 2 étapes)**

1. **Monter le MCP** dans `~/.gemini/config/mcp_config.json` :

```json
{
  "mcpServers": {
    "gagent": { "command": "gagent", "args": ["mcp-serve"] }
  }
}
```

2. **Déléguer via Subagent** (coller dans le chat ou enregistrer dans `.agents/rules/gagent-offload.md`) :

```markdown
Pour l'analyse d'architecture complexe, la revue de code indépendante ou la recherche longue :
1. Définis un sous-agent avec `define_subagent(Name="carbon-web", EnableMCPTools=True, ...)`.
2. Invoque-le via `invoke_subagent(TypeName="carbon-web", Model="flash", ...)` pour lancer la tâche avec `gagent_task_start` et suivre `gagent_task_status` (en cas de `needs_approval`, demande confirmation avant `gagent_task_reply(user_confirmed=True)`).
```

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **MCP HTTPS durci via Tailscale Funnel (4 commandes)**

```bash
./install.sh && gagent login && gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60   # 127.0.0.1:18088 (aucun conflit avec :8080 Caddy)
gagent mcp-http funnel on                          # Expose uniquement /<secret-192bits> en HTTPS 443 h2
gagent mcp-http token --ttl 30m                    # Jeton auto-expirable 30m (couper : tailscale funnel off)
```

<img src="../assets/vertex.svg" width="16" height="16" align="absmiddle" /> **TUI, CLI & Sécurité Zero-Trust**

```bash
gagent                                              # TUI plein écran (copie souris directe + pygments)
gagent resume [mot-clé]                             # Rechercher et reprendre tout chat web (alias : gagent -r)
gagent chat "Audite @src/mcp_http.py"               # CLI direct (@file joint un texte; --output-format json)
gagent gateway start --daemon                       # Passerelle locale 127.0.0.1:18080 compatible Vertex AI
```

| Protection | Garantie |
|---|---|
| **Chemin furtif 192 bits** | `404` vide sans en-tête `Server` sur tout autre chemin (invisible aux scanners CT) |
| **Jetons HMAC à TTL** | Jetons `gmt1` temporaires avec `readonly`/`CIDR` et `revoke <jti>` ; clé maître interdite dans l'URL |
| **Fail2Ban & Origin** | 5 échecs bannissent l'IP 15 min ; blocage `403` des en-têtes `Origin` contre CSRF et DNS rebinding |
| **Zéro Shell local & `0600`** | Aucun outil shell arbitraire, pas d'`@file` via MCP, confirmation humaine sur `154`, arrêt après 60m d'inactivité et fichiers `0600` dans `~/.config/gagent/` |
