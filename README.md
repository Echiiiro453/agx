**gagent (`gemini-agent`) — 终端全屏 TUI、Vertex AI 兼容网关与 MCP Server 单文件客户端**

`gagent` 将 Gemini 网页版 Agent（BG3 GraphQL HTTP `executeSubscription`、双工 WebChannel v8 `/v1/executeGraphqlStream` 与 `batchexecute` 控制面）完整封装为**单文件可执行二进制程序（`bin/gagent`）**与**纯文本自包含单文件 Bash 命令脚本（`bin/gagent.sh`）**。默认锁定 `4 Carbon` 模型、最高思考强度 `effort=max`（`THINKING_LEVEL_DEEP_THINK`）与任务模式 `feature_mode=remy`。

**核心能力概览**

- **单文件双形态交付**：提供确定性脱敏打包的单文件可执行程序 `bin/gagent`（PEP 441 归档，随拷随用）与纯文本自包含脚本 `bin/gagent.sh`（带 SHA-256 完整性校验），核心通信仅依赖 Python 3 标准库与系统 `curl`（全屏 TUI 可选使用 `prompt_toolkit` 与 `pygments` 实现高级渲染，缺失时自动回退经典行式终端）。
- **全屏交互 TUI 与自由复制**：实时展开 `∴ Thinking` 思考竖线树、`pygments` 无边框遮挡语法高亮代码块与 Unicode 细框线表格；默认关闭鼠标捕获，终端鼠标可直接原生拖选复制任意代码，另提供 `/copy [code|编号]` 一键复制指定代码块与 `/export` `0600` 权限归档。
- **免传 ID 的网页历史会话选择器与分享短链解析**：执行 `gagent resume`（或 TUI 内 `/resume`）直接拉取账号下全部网页历史聊天列表，支持 `↑/↓` 滚选、实时打字过滤与分页加载更多；支持直接传入 `c_xxx`、网页会话 URL 或 `https://share.gemini.google/...` 分享短链定位并回放上下文。
- **完整兼容网页版交互选择卡片**：原生解析并渲染 `151` 多题单选/多选澄清问卷（含"其他"自定义输入，提交文本与网页端逐字节一致）、`154` 沙盒操作确认卡（强制人工确认，绝不静默代签）与 `<ElicitationsGroup>/<FollowUp>` 推荐追问选项。
- **标准 Google Cloud Vertex AI 兼容 HTTP/SSE 网关**：一键在本地 `127.0.0.1:18080` 暴露标准 Vertex AI 与 Gemini Developer API 端点，官方 Python `google-genai` / Node.js `@google/genai` SDK 无需改代码即可直连流式调用。
- **内置 Stdio MCP Server 与脱离进程后台任务引擎**：`gagent mcp-serve` 暴露 7 个标准 JSON-RPC 2.0 MCP 工具，后台任务采用 `start_new_session=True` 独立进程组与 `0600` 排他锁持久化账本，完美兼容短命按需调用器与长驻 MCP 客户端。

**快速安装与单文件直接运行**

方式一：一键安装到 `~/.local/bin/gagent`（同时创建别名 `gemini-agent`）

```bash
./install.sh
```

方式二：无需安装，直接运行单文件可执行程序或单文件 Bash 脚本

```bash
# 直接运行单文件二进制归档
./bin/gagent
./bin/gagent resume

# 或直接运行纯文本自包含单文件 Bash 命令（可单文件拷贝到任意机器直接执行）
./bin/gagent.sh status
```

方式三：从 `src/` 模块源码可复现重新打包（自动抹除构建机时间戳与 UID/GID 元数据）

```bash
./build.sh
```

**两步完成浏览器登录态同步**

1. 在终端运行：

```bash
gagent login
```

2. 在浏览器打开已登录的 `https://gemini.google.com/agent` -> 打开开发者工具 `Network` 面板 -> 右键任意发往 `gemini.google.com` 的请求选择 `Copy -> Copy as cURL`（或复制 `Request Headers` 中的 `cookie:` 行，也支持 `gagent login --from-stdin` / `gagent login --file cookies.txt`）。终端会自动提取并清洗 Cookie，以 `0600` 权限写入 `~/.config/gagent/cookie.txt`，并完成 XSRF 令牌与账号实时可用模型同步。

**全屏交互 TUI 与历史会话接续**

```bash
# 启动全屏交互 TUI（默认 4 Carbon + effort=max + remy 任务模式）
gagent

# 弹出网页全部历史会话列表交互选择并接续（无需手动查找会话 ID）
gagent resume
gagent resume 架构设计           # 弹出选择器并预填关键词过滤
gagent -r                        # 等价简写

# 直接接续指定会话 ID、网页 URL 或公开分享短链
gagent -r c_0123456789abcdef --timeout 600
gagent -r https://share.gemini.google/ExAmPlEShArE --timeout 600

# 启动 TUI 同时拉起内置 Vertex AI 兼容网关
gagent tui --with-gateway --gateway-port 18080
```

TUI 常用快捷键与斜杠命令：
- `Shift+Tab`：循环切换思考强度（`auto -> low -> medium -> high -> max`）
- `Ctrl+O`：切换思考过程展示模式（`expanded` 竖线树 / `compact` 折叠摘要 / `off` 隐藏）
- `Ctrl+P` / `/pick [编号]`：打开或收起交互选择面板（回答 `151` 多题问卷、确认 `154` 操作卡或点选推荐追问）
- `/resume [关键词|ID|URL]`（别名 `/continue`）：打开网页历史会话选择器或直接加载目标会话
- `/copy [code|编号]`：复制最新回复清洗后全文，或按编号（如 `/copy 1`、`/copy code`）单独复制纯净代码到剪贴板
- `/export [路径]`：将当前对话导出为 `0600` 权限的本地 Markdown 文件；提问框支持 `@文件路径` 内联本地文本源码（自动拦截敏感凭据文件）
- `/mouse`：开关鼠标滚轮捕获（默认关闭，确保终端鼠标可直接划选复制代码）
- `Ctrl+G` / `/gw start|stop|status|key|rotate|snippet|copy`：管理内置 Vertex AI 兼容 API 网关
- `/m <代号>` / `/e <档位>` / `/feature <remy|janus|vesper>` / `/mode <http|webchannel>` / `/save` / `/status` / `/models` / `/list [条数] [all]` / `/sync` / `/clear` / `/exit`

**单轮 CLI 与结构化 JSON / NDJSON 输出**

```bash
# 单轮流式对话（支持 @file 内联本地代码文件）
gagent chat "审阅 @src/mcp_server.py 的并发锁设计"

# 续聊与无参交互选会话续聊
gagent chat "继续完善异常处理" --continue
gagent chat -r "基于刚才的方案给出测试清单"

# 结构化机器可读输出（同步阶段自动静默，保证 stdout 100% 为合法 JSON / NDJSON）
gagent chat "给出三项性能指标" --output-format json
gagent chat "流式事件输出" --output-format ndjson

# 查看或修改持久化默认配置（内置默认：carbon + effort=max + remy）
gagent status --verify
gagent models --refresh
gagent use -m carbon -e max --feature-mode remy
gagent use --reset
```

**标准 Google Cloud Vertex AI 兼容 API 网关**

```bash
# 初始化配置并生成高熵 Vertex API Key（AQ.xxx 或 --key-style aiza，0600 权限）
gagent gateway init --port 18080

# 前台或后台守护进程启动网关
gagent gateway start
gagent gateway start --daemon
gagent gateway status
gagent gateway snippet --lang python --show-secrets
gagent gateway stop
```

官方 Python `google-genai` SDK 直连示例：

```python
from google import genai
from google.genai import types

client = genai.Client(
    vertexai=True,
    api_key="<YOUR_GATEWAY_API_KEY>",
    http_options=types.HttpOptions(base_url="http://127.0.0.1:18080"),
)

for chunk in client.models.generate_content_stream(
    model="gemini-4-carbon",
    contents="用三句话解释 HTTP/1.1 分块传输编码",
    config=types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(
            thinking_level="HIGH",
            include_thoughts=True,
        ),
    ),
):
    print(chunk.text or "", end="", flush=True)
```

**Stdio MCP Server 集成（`gagent mcp-serve`）**

在任意支持 MCP 的客户端配置中注册：

```json
{
  "mcpServers": {
    "gagent": {
      "command": "gagent",
      "args": ["mcp-serve"]
    }
  }
}
```

暴露的 7 个标准工具：
- `gagent_auth_status`：只读检查登录态、Cookie 健康度、默认配置与实时可用模型清单。
- `gagent_conversations_list`：只读列出网页历史聊天列表（支持关键字过滤与 `page_token` 分页）。
- `gagent_conversation_read`：只读读取指定会话内容、末轮父坐标、代码块与交互卡片（支持 `c_xxx`、网页 URL 或分享短链）。
- `gagent_task_start`：异步向云端 Agent 派发任务或续聊，使用独立脱离进程组 Worker 运行，立即返回 `task_id`。
- `gagent_task_status`：轮询异步任务进度与实时思考预览（状态机：`running` / `needs_input` / `needs_approval` / `completed` / `failed` / `cancelled`）。
- `gagent_task_reply`：对任务续聊、提交 `151` 多题问卷答案数组，或经用户明确授权后携带 `user_confirmed: true` 响应 `154` 操作确认卡。
- `gagent_task_cancel`：安全校验 Worker 身份并通过进程组信号连同子 `curl` 进程一并终止。

MCP 安全边界契约：
- 云端沙盒弹出 `154` 高危操作确认卡片时，任务状态强制停在 `needs_approval`，必须向终端用户展示完整警告与命令详情并取得明确同意后，显式传入 `user_confirmed: true` 方可提交。
- MCP 层严格不解析、不自动展开提示词中的 `@file` 本地路径，防止远端网页内容通过间接提示词注入诱导读取本地文件外传。

**配置目录与安全隐私规范**

- 所有运行态敏感文件（`cookie.txt`、`session_state.json`、`.session_state.lock`、`session.env`、`gateway_config.json`、`gateway.env`、`.repl_history`、`mcp_tasks/`）统一存放在 `~/.config/gagent/`（可通过环境变量 `GEMINI_AGENT_HOME` 自定义），目录权限 `0700`、文件权限 `0600`，辅以跨进程 `flock` 排他锁保护。
- 本地网关默认仅绑定 `127.0.0.1` 回环地址并采用常量时间密钥比对；底层 `curl` 全部通过 `0600` 临时配置文件（`-K`）传递请求头与请求体，不在系统进程参数表（`ps aux`）中暴露任何 Cookie 或令牌。
