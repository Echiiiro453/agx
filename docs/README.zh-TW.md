<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>Gemini 網頁版 Agent 的單檔終端機 TUI、Vertex AI 相容閘道與 Tailscale 公網加固 MCP Server</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.zh-TW.md"><strong>繁體中文</strong></a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **AI 一鍵全自動設定（強烈推薦）** — 點擊下方程式碼區塊右上角複製整段提示詞，貼給 **Claude Code、Cursor、Codex 或任何本機 AI 助手**，一次放行即可自動完成安裝、登入同步與 Tailscale 公網加固 MCP 部署：

```text
請幫我在本機一鍵設定並驗證 gagent（含瀏覽器登入同步與 Tailscale Funnel 公網加固 MCP 閘道），按以下確定性步驟執行，除需我在瀏覽器複製一次 Cookie 或點擊一次 Tailscale 授權連結外全程自動完成：

1. 安裝單檔指令：在 gagent 儲存庫根目錄執行 `./install.sh`，確認 `~/.local/bin` 已在 PATH 中，執行 `gagent --help` 驗證可用。
2. 登入態同步（0600）：若 `gagent status` 顯示未登入，先提示我"開啟已登入的 https://gemini.google.com/agent -> F12 Network 面板 -> 右鍵任一請求選擇 Copy as cURL"，同時在終端機執行 `gagent login` 自動擷取剪貼簿完成同步；隨後執行 `gagent use -m carbon -e max --feature-mode remy` 鎖定最高配置。
3. 啟動本機加固遠端 MCP 閘道：執行 `gagent mcp-http start --daemon --idle-timeout 60`（預設綁定 127.0.0.1:18088，與本機 8080 連接埠的 Caddy/前端零衝突）。
4. 設定 Tailscale Funnel 公網 HTTPS 443 加密路徑：
   - 檢查 `tailscale status` 確保本機已登入 Tailscale。
   - 執行 `gagent mcp-http funnel on`（底層透過 `--https=443 --set-path /<192-bit隱藏路徑>` 將該路徑無緩衝分流至 `127.0.0.1:18088`，根路徑 `/` 仍可留給 8080 服務互不干擾）。
   - 若輸出 Tailscale 控制台啟用 HTTPS / Funnel 的授權 URL，請將該 URL 展示給我點擊開啟，開啟後重跑一次 `gagent mcp-http funnel on` 並用 `gagent mcp-http funnel status` 確認生效。
5. 簽發短期權杖並自檢：執行 `gagent mcp-http token --ttl 30m --json`，對本機端點執行一次 `tools/list` JSON-RPC 連通性自檢；通過後清晰輸出：① 公網 Streamable HTTP MCP 位址、② 30 分鐘自動失效的 Bearer Token 與遠端 curl 驗證指令、③ 聯調結束一鍵關閉公網暴露的指令 `tailscale funnel off`。
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **核心亮點**

- **單檔雙形態交付** — 提供確定性去識別化打包的單檔執行檔 `bin/gagent` 與純 ASCII 自包含腳本 `bin/gagent.sh`；核心僅依賴 Python 3 標準函式庫與 `curl`，預設鎖定 **`4 Carbon` + `effort=max`（Deep Think）+ `remy` 任務模式**。
- **全螢幕 TUI 與自由複製** — 即時展開 `∴ Thinking` 思考樹、`pygments` 語法醒目提示與細框表格；預設關閉滑鼠擷取可直接拖曳選取複製，支援 `/copy [code|編號]` 與 `0600` `/export`。
- **免傳 ID 的網頁歷史選擇器與互動卡片** — `gagent resume` 直接搜尋/滾選全部網頁對話，支援 `c_xxx`、網頁 URL 與 `share.gemini.google` 分享短網址；完整相容 `151` 多題問卷、`154` 操作確認卡（強制人工確認）與推薦追問。
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Vertex AI 相容閘道** — 本機 `127.0.0.1:18080` 暴露標準 Vertex AI / Gemini HTTP & SSE 端點，官方 `google-genai` / `@google/genai` SDK 零改程式碼直連。
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **本機 Stdio + Tailscale 公網加固 MCP** — 同時支援本機 `mcp-serve` 與遠端 `mcp-http`（相容 Tailscale Funnel HTTPS 443 `h2` 與 Caddy 無緩衝串流），內建 8 層零信任公網防線。

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **手動 4 步極速設定**

```bash
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60
gagent mcp-http funnel on && gagent mcp-http token --ttl 30m
# 聯調結束隨時關閉公網暴露：tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **日常對話與 TUI 速查**

```bash
gagent                                              # 啟動全螢幕互動 TUI
gagent resume [關鍵字]                               # 彈出網頁歷史會話選擇器 (簡寫: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # 接續指定分享短網址 / URL / c_xxx
gagent chat "審閱 @src/mcp_http.py"                  # 單輪對話 (@file 內嵌本機文字)
gagent chat "輸出結構化結果" --output-format json    # 純淨 JSON / ndjson 輸出
gagent gateway start --daemon                       # 啟動本機 127.0.0.1:18080 Vertex AI 相容閘道
```

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **本機 Stdio MCP 與 8 層安全邊界**

- **本機 Stdio 設定**：`{"mcpServers": {"gagent": {"command": "gagent", "args": ["mcp-serve"]}}}`（提供 7 個標準工具）。
- **8 層零信任防護**：192-bit 隱藏路徑（未命中靜默回傳空體 `404` 並抹除 `Server` 標頭）、HMAC-SHA256 限時/限權/限 CIDR 權杖與 `revoke <jti>` 即時撤銷、嚴禁永久主金鑰寫入 URL、內建 Fail2Ban（5 次失敗封鎖 IP 15 分鐘）、嚴格 Host 與瀏覽器 Origin 跨站攔截、會話與權杖指紋強綁定、零本機任意 Shell 通道及 `154` 卡片強制人工確認、閒置自動熔斷關停與 `~/.config/gagent/`（`0700`/`0600`）去敏稽核日誌。
