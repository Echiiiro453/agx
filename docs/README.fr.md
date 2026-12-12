<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>TUI terminal mono-fichier, passerelle compatible Vertex AI et serveur MCP public durci pour Gemini Web Agent</p>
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
> **Configuration automatique en un seul Prompt (Recommandé)** — Copiez ce prompt dans **Claude Code, Cursor, Codex ou tout agent IA local** pour installer, authentifier et exposer votre serveur MCP HTTPS durci via Tailscale Funnel en une seule fois :

```text
Configure et vérifie automatiquement gagent (y compris la synchronisation du cookie navigateur et la passerelle MCP HTTPS durcie via Tailscale Funnel) sur ma machine. Ne fais une pause que si je dois copier une requête navigateur ou cliquer sur un lien d'autorisation Tailscale :

1. Installer le binaire unique : À la racine du dépôt gagent, exécute `./install.sh`, vérifie que `~/.local/bin` est dans le PATH et teste `gagent --help`.
2. Synchroniser la session (0600) : Si `gagent status` indique non connecté, lance `gagent login` (écoute du presse-papiers) et invite-moi à ouvrir `https://gemini.google.com/agent` -> DevTools Network -> clic droit -> "Copy as cURL". Verrouille ensuite le profil maximal avec `gagent use -m carbon -e max --feature-mode remy`.
3. Démarrer la passerelle MCP HTTP locale durcie : Exécute `gagent mcp-http start --daemon --idle-timeout 60` (écoute sur `127.0.0.1:18088`, aucun conflit avec Caddy sur `:8080`).
4. Monter la route furtive Tailscale Funnel HTTPS 443 :
   - Vérifie `tailscale status` puis lance `gagent mcp-http funnel on` pour router uniquement `/<chemin-secret-192bits>` en HTTPS 443 (`h2` sans tampon) vers `127.0.0.1:18088`.
   - Si Tailscale affiche une URL d'activation HTTPS / Funnel, montre-la-moi pour validation puis relance `gagent mcp-http funnel on` et `gagent mcp-http funnel status`.
5. Émettre un jeton éphémère et auto-tester : Exécute `gagent mcp-http token --ttl 30m --json`, teste `tools/list` en JSON-RPC local et affiche : (1) l'URL publique Streamable HTTP MCP, (2) le Bearer Token valable 30 min avec la commande curl de test, et (3) la commande de coupure immédiate `tailscale funnel off`.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Points forts**

- **Distribution mono-fichier** — Binaire exécutable reproductible (`bin/gagent`) et script Bash autonome pur ASCII (`bin/gagent.sh`), basés uniquement sur la bibliothèque standard Python 3 et `curl`, verrouillés par défaut sur **`4 Carbon` + `effort=max` (Deep Think) + mode `remy`**.
- **TUI plein écran et copie directe** — Arbre `∴ Thinking` en temps réel, coloration `pygments` et capture souris désactivée par défaut pour sélectionner/copier nativement (plus `/copy [code|N]` et `/export` en `0600`).
- **Sélecteur d'historique web & cartes interactives** — `gagent resume` recherche et reprend toutes vos conversations web sans ID manuel ; compatible `c_xxx`, URLs et liens `share.gemini.google`, questionnaires `151`, cartes d'approbation `154` et suggestions.
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Passerelle compatible Vertex AI** — Expose `127.0.0.1:18080` pour les SDK officiels `google-genai` et `@google/genai` sans modification de code.
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **Serveur MCP double mode durci** — `stdio` local (`mcp-serve`) + passerelle distante `Streamable HTTP` & `SSE` (`mcp-http`) à 8 couches Zero-Trust compatible Tailscale Funnel HTTPS 443 (`h2`) et Caddy.

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **Démarrage manuel (4 étapes)**

```bash
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60
gagent mcp-http funnel on && gagent mcp-http token --ttl 30m
# Couper l'exposition publique à tout moment : tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **Commandes TUI & CLI courantes**

```bash
gagent                                              # Lancer le TUI plein écran
gagent resume [mot-clé]                             # Sélecteur d'historique web (alias : gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # Reprendre un lien partagé / URL / c_xxx
gagent chat "Analyse @src/mcp_http.py"              # Appel direct (@file intègre un fichier texte local)
gagent chat "Résultat JSON" --output-format json    # Sortie JSON / ndjson propre
gagent gateway start --daemon                       # Démarrer la passerelle Vertex AI sur 127.0.0.1:18080
```

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **Défense Zero-Trust en 8 couches**

Préfixe furtif 192 bits (`404` vide contre les scanners CT), jetons HMAC-SHA256 limités en durée/portée/CIDR avec révocation instantanée `revoke <jti>`, interdiction de la clé maître dans l'URL, Fail2Ban intégré (5 échecs -> bannissement IP 15 min), filtrage strict `Host`/`Origin` anti-CSRF et DNS rebinding, liaison forte session-jeton, zéro shell local arbitraire (`user_confirmed: true` requis sur les cartes `154`) et arrêt automatique après inactivité avec journal d'audit `0600` sous `~/.config/gagent/`.
