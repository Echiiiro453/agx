<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>Gemini 网页版 Agent 的单文件终端 TUI、Vertex AI 兼容网关与 Tailscale 公网加固 MCP Server</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md"><strong>简体中文</strong></a> ·
    <a href="README.zh-TW.md">繁體中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md">한국어</a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **AI 一键全自动配置（强烈推荐）** — 直接点击代码块右上角复制整段提示词，发给 **Claude Code、Cursor、Codex 或任意本地 AI 助手**，一次放行即可自动走完安装、登录同步与 Tailscale 公网加固 MCP 部署：

```text
请帮我在本机一键配置并验证 gagent（含浏览器登录同步与 Tailscale Funnel 公网加固 MCP 网关），按以下确定性步骤执行，除需要我在浏览器复制一次 Cookie 或点击一次 Tailscale 授权链接外全程自动完成：

1. 安装单文件命令：在 gagent 仓库根目录执行 `./install.sh`，确认 `~/.local/bin` 已在 PATH 中，运行 `gagent --help` 验证可用。
2. 登录态同步（0600）：若 `gagent status` 显示未登录，先提示我"打开已登录的 https://gemini.google.com/agent -> F12 Network 面板 -> 右键任意请求选择 Copy as cURL"，同时在终端运行 `gagent login` 自动捕获剪贴板完成同步；随后执行 `gagent use -m carbon -e max --feature-mode remy` 锁定最高配置。
3. 启动本地加固远程 MCP 网关：执行 `gagent mcp-http start --daemon --idle-timeout 60`（默认绑定 127.0.0.1:18088，与本机 8080 端口的 Caddy/前端零冲突）。
4. 配置 Tailscale Funnel 公网 HTTPS 443 加密路径：
   - 检查 `tailscale status` 确保本机已登录 Tailscale。
   - 执行 `gagent mcp-http funnel on`（底层通过 `--https=443 --set-path /<192-bit隐藏路径>` 将该路径无缓冲分流至 `127.0.0.1:18088`，根路径 `/` 仍可留给 8080 服务互不干扰）。
   - 若输出 Tailscale 控制台启用 HTTPS / Funnel 的授权 URL，请将该 URL 展示给我点击开启，开启后重跑一次 `gagent mcp-http funnel on` 并用 `gagent mcp-http funnel status` 确认生效。
5. 签发短期令牌并自检：执行 `gagent mcp-http token --ttl 30m --json`，对本地端点执行一次 `tools/list` JSON-RPC 连通性自检；通过后清晰输出：① 公网 Streamable HTTP MCP 地址、② 30 分钟自动失效的 Bearer Token 与远程 curl 验证命令、③ 联调结束一键关闭公网暴露的命令 `tailscale funnel off`。
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **核心亮点**

- **单文件双形态交付** — 提供确定性脱敏打包的单文件二进制 `bin/gagent` 与纯文本自包含脚本 `bin/gagent.sh`；核心仅依赖 Python 3 标准库与 `curl`，默认锁定 **`4 Carbon` + `effort=max`（Deep Think）+ `remy` 任务模式**。
- **全屏 TUI 与自由复制** — 实时展开 `∴ Thinking` 思考竖线树、`pygments` 语法高亮与细框表格；默认关闭鼠标捕获可直接原生拖选复制，支持 `/copy [code|编号]` 与 `0600` `/export`。
- **免传 ID 的网页历史选择器与交互卡片** — `gagent resume` 直接搜索/滚选全部网页聊天，支持 `c_xxx`、网页 URL 与 `share.gemini.google` 分享短链；完整兼容 `151` 多题问卷、`154` 操作确认卡（强制人工确认）与推荐追问。
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Vertex AI 兼容网关** — 本地 `127.0.0.1:18080` 暴露标准 Vertex AI / Gemini HTTP & SSE 端点，官方 `google-genai` / `@google/genai` SDK 零改代码直连。
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **本地 Stdio + Tailscale 公网加固 MCP** — 同时支持本地 `mcp-serve` 与远程 `mcp-http`（适配 Tailscale Funnel HTTPS 443 `h2` 与 Caddy 无缓冲流），内置 8 层零信任公网防线。

```mermaid
flowchart LR
    Cloud["远端 Agent / 云端沙盒"] -- "HTTPS 443 (h2 / 无缓冲流)" --> Funnel["Tailscale Funnel (*.ts.net)"]
    Funnel -- "/mcp_<192位隐藏路径>" --> Guard["gagent mcp-http (127.0.0.1:18088)\nHMAC 限时令牌 · Fail2Ban · Origin 隔离"]
    Guard -- "脱离进程组 Worker (0600)" --> BG3["Gemini 4 Carbon (effort=max)"]
```

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **手动 4 步极速配置**

```bash
# 1. 安装单文件程序并同步浏览器登录态（运行 login 后在 gemini.google.com/agent Network 面板 Copy as cURL）
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy

# 2. 启动后台加固 HTTP MCP 网关（默认 127.0.0.1:18088，空闲 60 分钟自动熔断关停）
gagent mcp-http start --daemon --idle-timeout 60

# 3. 开启 Tailscale Funnel 公网 HTTPS 443 隐藏路径映射（免改现有 8080 Caddy）
gagent mcp-http funnel on          # 若走 Caddy 反代可执行: gagent mcp-http caddy-snippet

# 4. 签发发给云端使用的 30 分钟限时子令牌（加 --scope readonly 可限制仅只读工具）
gagent mcp-http token --ttl 30m

# 联调完毕随时一键关闭公网暴露（域名永久保留）
tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **日常对话与 TUI 速查**

```bash
gagent                                              # 启动全屏交互 TUI
gagent resume [关键词]                               # 弹出网页历史会话选择器 (简写: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # 接续指定分享短链 / 网页 URL / c_xxx
gagent chat "审阅 @src/mcp_http.py"                  # 单轮对话 (@file 内联本地文本)
gagent chat "输出结构化结果" --output-format json    # 纯净 JSON / ndjson 输出
gagent gateway start --daemon                       # 启动本地 127.0.0.1:18080 Vertex AI 兼容网关
```

| TUI 快捷操作 | 说明 |
|---|---|
| `Shift+Tab` / `Ctrl+O` | 切换思考强度 (`auto..max`) / 切换思考树展示 (`expanded/compact/off`) |
| `Ctrl+P` / `/pick` | 打开交互选择面板（回答 `151` 问卷、确认 `154` 卡片、点选推荐追问） |
| `/resume` / `/export` | 搜索接续网页历史会话 / 导出当前会话为 `0600` Markdown |
| `/copy [code\|编号]` / `/mouse` | 复制清洗后回复或指定代码块 / 开关鼠标滚轮捕获 |
| `Ctrl+G` / `/gw` | 管理内置 Vertex AI 兼容网关 |

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **本地 Stdio MCP 与 8 层公网安全边界**

- **本地 Stdio 配置**：`{"mcpServers": {"gagent": {"command": "gagent", "args": ["mcp-serve"]}}}`（含 `gagent_auth_status`、`gagent_conversations_list`、`gagent_conversation_read`、`gagent_task_start`、`gagent_task_status`、`gagent_task_reply`、`gagent_task_cancel` 共 7 个工具）。
- **8 层零信任防护**：① **192-bit 隐藏路径**对扫描器静默返回空体 `404` 并抹除 `Server` 头；② **HMAC-SHA256 限时/限权/限 IP 子令牌**（支持 `revoke <jti>` 秒级热吊销）；③ **禁止永久主密钥写入 URL**；④ **Fail2Ban** 5 次失败自动封禁 IP 15 分钟；⑤ **严格 Host 与浏览器 Origin 跨站拦截**；⑥ **会话与令牌指纹强绑定**及 `512 KB` 请求体硬上限；⑦ **零本机任意 Shell 通道**、MCP 层隔离 `@file`、云端 `154` 高危操作强制 `user_confirmed: true`；⑧ **空闲自动熔断关停** + `~/.config/gagent/`（`0700`/`0600`）脱敏审计日志。
