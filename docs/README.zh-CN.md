<div align="center">
  <img src="../assets/logo.svg" width="84" height="84" alt="gagent logo" />
  <br/>
  <strong>gagent</strong> · <strong>让你的 Antigravity 与 Gemini 高阶额度翻倍 (2× Quota)</strong>
  <p>将账号独立的 Gemini 网页版算力池（<code>4 Carbon · Deep Think</code>）零依赖桥接为 Antigravity 子代理 MCP、Tailscale 公网加固 MCP、Vertex AI 网关与全屏终端 TUI。</p>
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
> **AI 一键全自动配置** — 复制下方整段提示词发给 **Antigravity、Claude Code、Cursor 或 Codex**，一次确认即可自动完成安装、登录、挂载 MCP 与 Tailscale 公网接入：

```text
请帮我在本机一键配置 gagent 以实现 Antigravity / Gemini 额度翻倍（除需我在浏览器复制一次 cURL 或点击一次 Tailscale 授权链接外全程自动完成）：

1. 在 gagent 仓库根目录运行 `./install.sh`，并验证 `gagent --help` 可用。
2. 若 `gagent status` 未登录，运行 `gagent login` 监听剪贴板，提示我打开已登录的 `https://gemini.google.com/agent` -> F12 Network -> 右键任意请求选择 "Copy as cURL"；同步后执行 `gagent use -m carbon -e max --feature-mode remy`。
3. 将 `"gagent": {"command": "gagent", "args": ["mcp-serve"]}` 安全合并写入 `~/.gemini/config/mcp_config.json`（保留我原有的其他 MCP 配置）。
4. 如需同时开启 Tailscale 公网 HTTPS MCP：运行 `gagent mcp-http start --daemon --idle-timeout 60` 与 `gagent mcp-http funnel on`（若输出 Tailscale 授权链接请发我点击后重跑），执行 `gagent mcp-http token --ttl 30m` 输出公网接入地址、30 分钟限时令牌及关闭命令 `tailscale funnel off`。
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **为什么能让额度翻倍？**

同一个 Google 账号拥有**两套完全独立的配额池**：IDE/CLI 配额（Antigravity / API）与 **Gemini 网页版云端沙盒（`gemini.google.com/agent`）**。`gagent` 把网页版 `4 Carbon (effort=max)` 封装为标准 MCP 工具，让 Antigravity 通过轻量 `flash` 子代理把重度架构推演、代码审计与长耗时调研卸载到网页端并行执行，主会话高阶配额消耗直降一半以上。

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **在 Antigravity 中挂载 MCP 并创建 Subagent（2 步到位）**

1. **注册全局 MCP**（编辑 `~/.gemini/config/mcp_config.json`）：

```json
{
  "mcpServers": {
    "gagent": { "command": "gagent", "args": ["mcp-serve"] }
  }
}
```

2. **创建并委派 Subagent 卸载算力** — 直接发给 Antigravity，或写入项目规则 `.agents/rules/gagent-offload.md`：

```markdown
遇到深度架构推演、跨文件独立代码评审或长耗时调研时：
1. 调用 `define_subagent(Name="carbon-web", EnableMCPTools=True, ...)` 定义具备 MCP 权限的子代理；
2. 调用 `invoke_subagent(TypeName="carbon-web", Model="flash", ...)`，在子代理内用 `gagent_task_start` 异步派发给网页版 4 Carbon 执行并用 `gagent_task_status` 轮询结果（若返回 `needs_approval`，必须先请用户确认再调 `gagent_task_reply(user_confirmed=True)`）。
```

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **Tailscale Funnel 公网加固 HTTPS MCP（4 行命令）**

```bash
./install.sh && gagent login && gagent use -m carbon -e max --feature-mode remy
gagent mcp-http start --daemon --idle-timeout 60   # 监听 127.0.0.1:18088 (与现有 :8080 Caddy 零冲突)
gagent mcp-http funnel on                          # 仅将 /<192位隐藏路径> 挂载至 HTTPS 443 h2 无缓冲流
gagent mcp-http token --ttl 30m                    # 签发 30 分钟自动失效令牌 (联调结束关闭: tailscale funnel off)
```

> 跨机远程 Streamable HTTP 挂载（需先加 `--allow-query-token`）：
> `{"mcpServers": {"gagent-remote": {"url": "https://<设备.tailnet.ts.net>/<隐藏路径>/mcp?token=<gmt1短期令牌>"}}}`

<img src="../assets/vertex.svg" width="16" height="16" align="absmiddle" /> **终端 TUI、单轮 CLI 与 Vertex AI 网关**

```bash
gagent                                              # 启动全屏 TUI (默认关闭鼠标捕获可直接拖选复制代码)
gagent resume [关键词]                               # 免传 ID 搜索接续全部网页历史聊天 (简写: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # 直接接续分享短链 / 网页 URL / c_xxx
gagent chat "审阅 @src/mcp_http.py"                  # 单轮对话 (@file 内联本地文本; --output-format json)
gagent gateway start --daemon                       # 启动本地 127.0.0.1:18080 Vertex AI SDK 兼容网关
```

| TUI 快捷操作 | 功能 |
|---|---|
| `Shift+Tab` / `Ctrl+O` | 切换思考强度 (`auto..max`) / 切换 `∴ Thinking` 思考树 (`expanded/compact/off`) |
| `Ctrl+P` / `/pick` / `/resume` | 回答 `151` 问卷与 `154` 确认卡 / 实时搜索切换网页历史会话 |
| `/copy [code\|编号]` / `/export` | 一键复制清洗后回复或第 N 个代码块 / 导出 `0600` Markdown |

**公网零信任安全防线**

| 防护层 | 安全保证 |
|---|---|
| **192-bit 隐藏路径** | 未命中随机路径前缀一律静默返回空体 `404` 并抹除 `Server` 头，CT 日志扫描器零指纹可辨 |
| **HMAC 限时/限权令牌** | `gmt1` 短期令牌自动过期，支持绑定 `readonly` 或来源 `CIDR` 及 `revoke <jti>` 秒级吊销，严禁永久主密钥上 URL |
| **Fail2Ban 与 Origin 隔离** | 5 次失败自动封禁 IP 15 分钟；默认 `403` 拦截全部浏览器跨域 `Origin`，阻断 CSRF 与 DNS Rebinding |
| **零本地 Shell 与 `0600`** | 无任何本机任意 Shell 执行工具、MCP 层不展开 `@file`、`154` 高危卡强制人工确认、60 分钟空闲自动关停、凭证全量 `0600` 存于 `~/.config/gagent/` |
