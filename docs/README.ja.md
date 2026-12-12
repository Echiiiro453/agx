<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>Gemini Web Agent 向け単一ファイルターミナル TUI・Vertex AI 互換ゲートウェイ・Tailscale 公開強化型 MCP サーバー</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.zh-TW.md">繁體中文</a> ·
    <a href="README.ja.md"><strong>日本語</strong></a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **AI ワンプロンプト自動セットアップ（推奨）** — 以下のプロンプトをコピーして **Claude Code、Cursor、Codex などのローカル AI エージェント** に貼り付けるだけで、インストール・認証同期・Tailscale Funnel HTTPS MCP 公開まで一括で完了します：

```text
私のマシンで gagent（ブラウザ Cookie 同期と Tailscale Funnel HTTPS 強化型 MCP ゲートウェイを含む）を自動セットアップして検証してください。ブラウザでの "Copy as cURL" 操作と Tailscale 認証 URL のクリックが必要な場合のみ一時停止してください：

1. 単一ファイルバイナリの導入：gagent リポジトリのルートで `./install.sh` を実行し、`~/.local/bin` が PATH に含まれていることを確認して `gagent --help` を検証する。
2. セッション同期（0600）：`gagent status` が未ログインの場合、`gagent login`（クリップボード待機）を起動し、ログイン済みの `https://gemini.google.com/agent` -> DevTools Network -> 任意のリクエストを右クリック -> "Copy as cURL" を案内する。同期後、`gagent use -m carbon -e max --feature-mode remy` で最高設定に固定する。
3. ローカル強化型 MCP HTTP ゲートウェイの起動：`gagent mcp-http start --daemon --idle-timeout 60` を実行する（デフォルトは `127.0.0.1:18088` のため、既存の `:8080` Caddy 等と競合しない）。
4. Tailscale Funnel HTTPS 443 ステルス経路のマウント：
   - `tailscale status` を確認し、`gagent mcp-http funnel on` を実行して `/<192bit秘密パス>` のみを HTTPS 443（`h2` 非バッファストリーム）経由で `127.0.0.1:18088` にルーティングする（ルート `/` は既存サービス用に維持可能）。
   - Tailscale 管理コンソールの有効化 URL が表示された場合は提示し、クリック後に再度 `gagent mcp-http funnel on` と `gagent mcp-http funnel status` で確認する。
5. 短期トークン発行と自己診断：`gagent mcp-http token --ttl 30m --json` を実行し、ローカルで JSON-RPC `tools/list` 疎通を確認した上で、① 公開 Streamable HTTP MCP URL、② 30 分有効の Bearer Token とリモート curl テストコマンド、③ 公開停止コマンド `tailscale funnel off` を出力する。
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **主な特徴**

- **単一ファイル配布** — 決定論的ビルドの単一実行バイナリ `bin/gagent` と純粋 ASCII 自己完結型 Bash スクリプト `bin/gagent.sh` を同梱。コア通信は Python 3 標準ライブラリと `curl` のみで動作し、デフォルトで **`4 Carbon` + `effort=max`（Deep Think）+ `remy` タスクモード** に設定済み。
- **フルスクリーン TUI と快適なコピー** — リアルタイム `∴ Thinking` 思考ツリー、`pygments` シンタックスハイライト、罫線テーブル表示。デフォルトでマウスキャプチャを無効化しておりドラッグ選択でそのままコピー可能（`/copy [code|番号]`、権限 `0600` の `/export` 対応）。
- **ID 不要の Web 履歴ピッカーと対話カード** — `gagent resume` で全 Web チャット履歴をインクリメンタル検索して再開可能。`c_xxx`、Web URL、`share.gemini.google` 短縮リンクに対応し、`151` 選択式アンケート、`154` 実行承認カード（人間による明示承認必須）、フォローアップ候補を完全再現。
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Vertex AI 互換ゲートウェイ** — `127.0.0.1:18080` で標準 Vertex AI / Gemini エンドポイントを公開し、公式 `google-genai` / `@google/genai` SDK からコード変更なしで接続可能。
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **ローカル Stdio + Tailscale 公開強化型 MCP** — ローカル `mcp-serve` とリモート `mcp-http`（Tailscale Funnel HTTPS 443 `h2` / Caddy 非バッファ配信対応）を備え、8 層のゼロトラスト防御を内蔵。

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **手動クイックスタート（4 ステップ）**

```bash
# 1. インストールとブラウザログイン同期（gemini.google.com/agent の Network タブで Copy as cURL）
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy

# 2. 強化型 HTTP MCP ゲートウェイをバックグラウンド起動（60 分無通信で自動停止）
gagent mcp-http start --daemon --idle-timeout 60

# 3. Tailscale Funnel HTTPS 443 にステルスパスを公開（既存の :8080 Caddy と共存可能）
gagent mcp-http funnel on          # Caddy 経由にする場合: gagent mcp-http caddy-snippet

# 4. リモート接続用の 30 分期限付きトークンを発行（読み取り専用は --scope readonly）
gagent mcp-http token --ttl 30m

# 作業終了後は 1 コマンドで外部公開を遮断（ドメインは永続保持）
tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **日常の TUI・CLI コマンド**

```bash
gagent                                              # フルスクリーン TUI を起動
gagent resume [キーワード]                           # Web 会話履歴ピッカーを開く (短縮: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # 共有リンク / URL / c_xxx から再開
gagent chat "@src/mcp_http.py をレビューして"        # 単発実行 (@file でローカルテキストを添付)
gagent chat "指標を出力" --output-format json        # スクリプト向け純粋 JSON / ndjson 出力
gagent gateway start --daemon                       # 127.0.0.1:18080 Vertex AI ゲートウェイ起動
```

| TUI 操作 | 機能 |
|---|---|
| `Shift+Tab` / `Ctrl+O` | 思考強度 (`auto..max`) の切替 / 思考ツリー表示 (`expanded/compact/off`) の切替 |
| `Ctrl+P` / `/pick` | 対話カード選択パネルを開く（`151` アンケート、`154` 操作承認、提案チップ） |
| `/resume` / `/export` | Web 履歴を検索して接続 / 現在の会話を `0600` Markdown に書き出し |
| `/copy [code\|N]` / `/mouse` | 整形済み応答または N 番目のコードブロックをコピー / マウスホイール取得切替 |
| `Ctrl+G` / `/gw` | 内蔵 Vertex AI 互換ゲートウェイの管理 |

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **ローカル Stdio MCP と 8 層セキュリティ**

- **ローカル Stdio 設定**：`{"mcpServers": {"gagent": {"command": "gagent", "args": ["mcp-serve"]}}}`（7 ツール提供）。
- **8 層ゼロトラスト防御**：① **192-bit ステルスパス**により CT ログスキャナへ空ボディ `404` を返却し `Server` ヘッダを秘匿；② **HMAC-SHA256 期限・スコープ・CIDR 制限トークン**（`revoke <jti>` で即時失効）；③ **永続マスターキーの URL クエリ埋め込み禁止**；④ **Fail2Ban**（5 回失敗で IP を 15 分遮断）；⑤ **Host / Origin 検証**による CSRF・DNS リバインディング防止；⑥ **セッションとトークン指紋の厳密バインド**および `512 KB` 上限；⑦ **任意のローカルシェル実行チャネル非搭載**・MCP での `@file` 展開無効化・`154` カードでの `user_confirmed: true` 必須化；⑧ **アイドル自動停止**と `~/.config/gagent/`（`0700`/`0600`）のマスキング監査ログ。
