**gagent (`gemini-agent`)**

Gemini 网页版 Agent 的单文件终端客户端、Vertex AI 兼容网关与双模加固 MCP Server（默认锁定 `4 Carbon` + `effort=max` + `remy` 任务模式）。核心仅依赖 Python 3 标准库与系统 `curl`，提供单文件二进制 `bin/gagent` 与纯文本自包含脚本 `bin/gagent.sh`。

**核心能力**

- **全屏 TUI 与自由复制**：实时 `∴ Thinking` 思考树、`pygments` 语法高亮与细框表格；默认关闭鼠标捕获可直接拖选复制，支持 `/copy [code|编号]` 与 `/export`（`0600`）。
- **网页历史选择器与交互卡片**：`gagent resume` 免传 ID 搜索/滚选全部网页聊天，兼容 `c_xxx`、网页 URL 与 `share.gemini.google` 短链；原生支持 `151` 多题问卷、`154` 操作确认卡与推荐追问。
- **Vertex AI 兼容网关**：本地 `127.0.0.1:18080` 暴露标准 Vertex AI / Gemini HTTP & SSE 端点，官方 `google-genai` / `@google/genai` SDK 零改代码直连。
- **本地 Stdio + 公网加固 HTTP/SSE MCP**：支持本地 `mcp-serve` 与公网 `mcp-http`（穿透 Tailscale Funnel HTTPS 443 `h2` 与 Caddy 无缓冲流），内置 192-bit 隐藏路径、HMAC 限时/限权/限 IP 子令牌、Fail2Ban 封禁、Origin 隔离与空闲自动关停。

**AI 一键全自动配置 Prompt（推荐）**

将下面整段提示词直接复制给你的本地 AI 编程助手（Claude Code / Codex / Cursor / Antigravity 等），一次确认即可自动完成安装、登录、Tailscale Funnel 公网加固 MCP 挂载与短期令牌签发：

```text
请帮我在本机一键配置并验证 gagent（含浏览器登录同步与 Tailscale Funnel 公网加固 MCP 网关），按以下确定性步骤执行，除需要我在浏览器复制一次 Cookie 或点击一次 Tailscale 授权链接外全程自动完成：

1. 安装单文件命令：在 gagent 仓库根目录执行 `./install.sh`，确认 `~/.local/bin` 已在 PATH 中，运行 `gagent --help` 验证可用。
2. 登录态同步：若 `gagent status` 显示未登录，先提示我"打开已登录的 https://gemini.google.com/agent -> F12 Network 面板 -> 右键任意请求选择 Copy as cURL"，同时在终端运行 `gagent login` 自动捕获剪贴板完成 0600 同步；同步后执行 `gagent use -m carbon -e max --feature-mode remy` 锁定最高配置。
3. 启动本地加固远程 MCP 网关：执行 `gagent mcp-http start --daemon --idle-timeout 60`（默认绑定 127.0.0.1:18088，不会与本机 8080 端口的 Caddy/前端冲突；如需本地 Vertex AI SDK 网关且端口空闲，可按需运行 `gagent gateway start --daemon`）。
4. 配置 Tailscale Funnel 公网 HTTPS 443 入口：
   - 检查 `tailscale status` 确保本机已登录 Tailscale。
   - 执行 `gagent mcp-http funnel on`（底层自动通过 `--https=443 --set-path /<192-bit隐藏路径>` 将该加密路径分流至 `127.0.0.1:18088`，若本机 `127.0.0.1:8080` 已有服务，可保留根路径 `/` 给 8080 互不干扰）。
   - 若命令输出 Tailscale 控制台启用 HTTPS / Funnel 的授权 URL，请把该 URL 展示给我点击开启，开启后重新执行一次 `gagent mcp-http funnel on` 并用 `gagent mcp-http funnel status` 确认生效。
5. 签发短期令牌并自检：执行 `gagent mcp-http token --ttl 30m --json`，用返回的令牌对本地端点执行一次 `tools/list` JSON-RPC 连通性自检；自检通过后，清晰输出：① 公网 Streamable HTTP MCP 地址、② 30 分钟自动失效的 Bearer Token 与远程 curl 验证命令、③ 联调结束一键关闭公网暴露的命令 `tailscale funnel off`。
```

**手动极简配置（4 步到位）**

```bash
# 1. 安装并同步浏览器登录态（运行 login 后在浏览器 gemini.google.com/agent Network 面板 Copy as cURL）
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy

# 2. 启动后台加固 HTTP MCP 网关（默认 127.0.0.1:18088，连续 60 分钟空闲自动熔断关停）
gagent mcp-http start --daemon --idle-timeout 60

# 3. 开启 Tailscale Funnel 公网 HTTPS 443 隐藏路径映射（首次使用若终端打印授权链接，点击启用即可）
gagent mcp-http funnel on          # 免改现有 8080 Caddy；若想走 Caddy 反代可执行: gagent mcp-http caddy-snippet

# 4. 签发发给云端使用的 30 分钟限时子令牌（加 --scope readonly 可限制仅只读工具）
gagent mcp-http token --ttl 30m

# 联调完毕随时一键关闭公网暴露（域名永久保留，下次一行命令重开）
tailscale funnel off
```

**日常对话与 TUI 速查**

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

**本地 Stdio MCP 配置**

在本地 MCP 客户端中加入 `{"mcpServers": {"gagent": {"command": "gagent", "args": ["mcp-serve"]}}}` 即可使用全部 7 个工具（`gagent_auth_status`、`gagent_conversations_list`、`gagent_conversation_read`、`gagent_task_start`、`gagent_task_status`、`gagent_task_reply`、`gagent_task_cancel`）。

**安全机制摘要**

所有凭证与审计日志存于 `~/.config/gagent/`（目录 `0700`、文件 `0600` + `flock` 排他锁，支持 `GEMINI_AGENT_HOME` 覆盖）；公网网关对未命中 192-bit 隐藏路径的扫描请求静默回空体 `404`、5 次失败触发 Fail2Ban 封禁 IP 15 分钟、禁止永久主密钥写入 URL、默认拦截全部浏览器跨域 `Origin`、零本机任意 Shell 通道，且云端 `154` 高危操作强制要求人工确认（`user_confirmed: true`）。
