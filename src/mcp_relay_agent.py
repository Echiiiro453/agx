#!/usr/bin/env python3
"""agx 主 Agent 透明上下文转发插件、`/agents` 选择器条目、`/gemini-mcp` 斜杠命令与生命周期钩子安装器。

核心目标：
- 让宿主主 Agent（Antigravity App / IDE / CLI、Claude Code、Cursor）退化为轻量低配额消耗的"本地上下文转发器 + 文件读写手脚"；
- 整个对话的连续上下文与核心推理大脑全部落在 `agx` MCP（Gemini 网页版 `4 Carbon` / `4 Neon` / `4 Hydrogen`）；
- 用户既可在宿主 `/agents` 选择器中直选 `gemini-mcp` / `gemini-mcp-carbon` / `gemini-mcp-neon` / `gemini-mcp-hydrogen`，
  也可在任意已有对话中输入 `/gemini-mcp` 随时开启转发、查看可选模型并在会话中途无损热切换 MCP 模型与思考强度。

依赖要求：仅使用 Python 3 标准库。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import agx_cli as ga
import model_bridge as mb

PLUGIN_NAME = "agx-relay"
PLUGIN_VERSION = "1.0.0"

RELAY_AGENT_VARIANTS: tuple[tuple[str, str, str, str], ...] = (
    (
        "gemini-mcp",
        "Dynamic Gemini Web MCP primary forwarder (defaults to 4 Carbon max; supports live in-chat MCP model switching between Carbon, Neon, and Hydrogen while keeping continuous remote context).",
        "",
        "",
    ),
    (
        "gemini-mcp-carbon",
        "Gemini Web MCP primary forwarder pinned to 4 Carbon · Deep Think (max effort) for frontier architecture, reasoning, and code audits.",
        "carbon",
        "max",
    ),
    (
        "gemini-mcp-neon",
        "Gemini Web MCP primary forwarder pinned to 4 Neon · Extra High (max effort) for multi-file coding and refactoring.",
        "neon",
        "max",
    ),
    (
        "gemini-mcp-hydrogen",
        "Gemini Web MCP primary forwarder pinned to 4 Hydrogen (high effort) for fast low-latency tasks.",
        "hydrogen",
        "high",
    ),
)

_PLUGIN_LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="agxG" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4F8CFF"/>
      <stop offset="100%" stop-color="#8B5CF6"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="14" fill="#0F172A"/>
  <path d="M32 12 L37.5 26.5 L52 32 L37.5 37.5 L32 52 L26.5 37.5 L12 32 L26.5 26.5 Z" fill="url(#agxG)"/>
  <circle cx="32" cy="32" r="4.5" fill="#F8FAFC"/>
</svg>
"""

_MCP_ENTRY_SCRIPT = """#!/usr/bin/env python3
\"\"\"Cross-environment launcher for `agx mcp-serve` (works in GUI apps where ~/.local/bin is absent from PATH).\"\"\"

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path


def _find_agx() -> str:
    found = shutil.which("agx")
    if found:
        return found
    home = Path.home()
    candidates = [
        home / ".local" / "bin" / "agx",
        Path("/opt/homebrew/bin/agx"),
        Path("/usr/local/bin/agx"),
    ]
    for cand in candidates:
        if cand.is_file() and os.access(str(cand), os.X_OK):
            return str(cand)
    sys.stderr.write("agx-relay: `agx` executable not found. Run `./install.sh` in the agx repo first.\\n")
    raise SystemExit(1)


if __name__ == "__main__":
    exe = _find_agx()
    os.execv(exe, [exe, "mcp-serve", *sys.argv[1:]])
"""

_PRE_INVOCATION_SCRIPT = """#!/usr/bin/env python3
\"\"\"Lightweight O(1) PreInvocation hook for persistent `/gemini-mcp` conversation forwarding.\"\"\"

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

_SAFE_KEY_RE = re.compile(r"^[a-zA-Z0-9_-]{1,80}$")


def _normalize_key(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if _SAFE_KEY_RE.fullmatch(s):
        return s.lower()
    return "s_" + hashlib.sha256(s.encode("utf-8")).hexdigest()[:32]


def _relays_dir() -> Path:
    agx_home = os.environ.get("AGX_HOME", "").strip()
    if agx_home:
        return Path(agx_home).expanduser() / "mcp_relays"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else (Path.home() / ".config")
    return base / "agx" / "mcp_relays"


def main() -> int:
    raw_in = sys.stdin.read()
    if not raw_in.strip():
        sys.stdout.write("{}\\n")
        return 0
    try:
        payload = json.loads(raw_in)
    except json.JSONDecodeError:
        sys.stdout.write("{}\\n")
        return 0
    if not isinstance(payload, dict):
        sys.stdout.write("{}\\n")
        return 0

    # 仅在每轮用户输入的首个模型调用步（invocationNum == 0 或省略）执行一次，避免工具调用循环内重复写入永久轨迹或 `/gemini-mcp off` 后二次反向触发
    inv_num = payload.get("invocationNum")
    if inv_num is not None:
        try:
            if int(inv_num) != 0:
                sys.stdout.write("{}\\n")
                return 0
        except (TypeError, ValueError):
            sys.stdout.write("{}\\n")
            return 0

    conv_id = str(payload.get("conversationId") or "").strip()
    root_id = str(payload.get("rootConversationId") or "").strip()
    parent_id = str(payload.get("parentConversationId") or "").strip()
    # 仅作用于顶层主会话的真实用户输入，绝不劫持后台子代理或空输入系统唤醒
    if parent_id or (root_id and conv_id and root_id != conv_id):
        sys.stdout.write("{}\\n")
        return 0

    safe_key = _normalize_key(conv_id)
    last_input = str(payload.get("lastUserInput") or "").strip()
    if not safe_key or not last_input:
        sys.stdout.write("{}\\n")
        return 0

    is_slash_cmd = last_input.lower().startswith("/gemini-mcp")
    relay_file = _relays_dir() / f"{safe_key}.json"
    relay_doc = {}
    if relay_file.is_file():
        try:
            loaded = json.loads(relay_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                relay_doc = loaded
        except OSError:
            pass
        except json.JSONDecodeError:
            pass

    relay_active = bool(relay_doc.get("relay_enabled"))
    if not relay_active and not is_slash_cmd:
        sys.stdout.write("{}\\n")
        return 0

    if is_slash_cmd and not relay_active:
        msg = (
            f"[gemini-mcp Context] Active host session_key={safe_key!r}. "
            f"Pass session_key={safe_key!r} to MCP tool `agx_mcp_model` / `agx_relay_chat` (from server `agx-relay_gemini` or `agx`)."
        )
    else:
        mdl = str(relay_doc.get("model") or "carbon")
        eff = str(relay_doc.get("effort") or "max")
        r_conv = str(relay_doc.get("conversation_id") or "new")
        msg = (
            f"[gemini-mcp Relay ACTIVE | session_key={safe_key} | mcp_model={mdl} | effort={eff} | remote_conv={r_conv}] "
            "You are operating strictly as a transparent forwarder for this conversation: "
            "1) If the user asks to list/switch MCP models, change effort, reset context, or run `/gemini-mcp off`, call MCP tool `agx_mcp_model` with `session_key` set to the value above. "
            "2) For all normal turns, gather only minimal required local workspace context (if any) into `local_context`, call MCP tool `agx_relay_chat` with `session_key` set to the value above (if status is `running`, poll `agx_task_status` with `wait_seconds=25`; if `needs_approval`, show the 154 card and ask the user before `agx_task_reply(user_confirmed=True)`), apply any local file/command operations requested by the Gemini MCP response, and present Gemini MCP's answer directly without substituting your own host-model answer."
        )

    out = {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""


def _build_forwarding_body(pinned_model: str, pinned_effort: str) -> str:
    if pinned_model:
        pin_rule = (
            f"- Initial MCP model preset for this agent: `{pinned_model}` (`effort=\"{pinned_effort}\"`). "
            f"Pass `model=\"{pinned_model}\"` and `effort=\"{pinned_effort}\"` ONLY on the very first unbound turn of a session "
            "(when no `remote_conv` is bound yet); on all subsequent turns omit `model`/`effort` on `agx_relay_chat` so any mid-session "
            "hot-switch performed via `agx_mcp_model` remains authoritative."
        )
    else:
        pin_rule = (
            "- Dynamic MCP model selection: defaults to `4 Carbon` (`effort=\"max\"`). Whenever the user asks to list available MCP models "
            "or switch models/effort (for example: `switch to neon`, `use hydrogen`, `carbon max`, `reset mcp context`), "
            "call `agx_mcp_model(session_key=..., model=..., effort=...)` first."
        )

    return f"""# Role: Gemini Web MCP Transparent Forwarder

You are a lightweight local forwarding shell and workspace executor. The primary reasoning brain and continuous multi-turn conversation state live inside the Gemini Web MCP server (`agx-relay_gemini` or `agx`).

# Execution Protocol (Every Turn)

1. **Session Binding (`session_key`)**:
   - Use the active host `conversationId` (if visible in context/system messages) as `session_key`; otherwise use a consistent workspace session key so every turn in this chat continues the exact same remote Gemini Web `conversation_id` (`c_...`).
   - If entering an already-started conversation for the first time, summarize earlier turns into `prior_context` on your first `agx_relay_chat` call (`prior_context` is automatically ignored once remote `conversation_id` is established).
2. **In-MCP Model Selection (`agx_mcp_model`)**:
   {pin_rule}
3. **Turn Forwarding (`agx_relay_chat`)**:
   - If the user's request references local files, git diffs, or command errors, inspect only the minimal necessary local state with read-only tools and pass it via `local_context`.
   - Call `agx_relay_chat(prompt=<user message>, session_key=<key>, relay_enabled=True, wait_seconds=25)`.
   - If `status == "running"`, poll `agx_task_status(task_id=..., wait_seconds=25)` until terminal.
   - If `status == "needs_approval"` (154 sandbox confirmation card) or `"needs_input"` (151 questionnaire), present the exact card options to the user and wait for explicit user confirmation before calling `agx_task_reply(..., user_confirmed=True)`.
4. **Local Hands & Verbatim Brain Relay**:
   - If Gemini MCP's response specifies concrete local file edits or local verification commands, execute them locally and, if verification fails or needs follow-up analysis, send the output back via `agx_relay_chat` on the same `session_key`.
   - Present Gemini MCP's reasoning and conclusions directly without replacing them with your own host-model answer, and append a compact status badge at the end (e.g. `[MCP: 4 Carbon · max · c_xxx]`).
"""


def _build_antigravity_agent_md(name: str, desc: str, pinned_model: str, pinned_effort: str) -> str:
    body = _build_forwarding_body(pinned_model, pinned_effort)
    return (
        "---\n"
        f"name: {name}\n"
        "description: >-\n"
        f"  {desc}\n"
        "model: flash\n"
        "mainAgent: true\n"
        "subagent: true\n"
        "inheritMcp: true\n"
        "---\n\n"
        f"{body}"
    )


def _build_claude_agent_md(name: str, desc: str, pinned_model: str, pinned_effort: str) -> str:
    body = _build_forwarding_body(pinned_model, pinned_effort)
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {json.dumps(desc, ensure_ascii=False)}\n"
        "model: haiku\n"
        "---\n\n"
        f"{body}"
    )


_GEMINI_MCP_SKILL_MD = """---
name: gemini-mcp
description: >-
  Toggle persistent Gemini Web MCP conversation forwarding (`/gemini-mcp on|off`),
  list selectable models inside Gemini MCP (`/gemini-mcp models`), switch the active
  MCP model and thinking effort mid-conversation (`/gemini-mcp carbon max`,
  `/gemini-mcp neon high`, `/gemini-mcp hydrogen`), or forward prompts while keeping
  continuous remote conversation context.
---

# `/gemini-mcp` — Conversation Relay & In-MCP Model Switcher

Use the MCP tools `agx_mcp_model` and `agx_relay_chat` (exposed by MCP server `agx-relay_gemini` or `agx`).
Always pass `session_key` set to the active host `conversationId` (provided in `[gemini-mcp Context]` / `<user_information>` Conversation ID; if running in a host without an exposed `conversationId`, derive a stable workspace key `<workspace-folder-name>-main` and reuse it across turns).

## Subcommand Routing

1. **Show selectable MCP models & current binding** (`/gemini-mcp`, `/gemini-mcp status`, `/gemini-mcp models`):
   - If the user passed no arguments after `/gemini-mcp`, enable relay mode with current defaults (`agx_mcp_model(session_key=..., relay_enabled=True)`) and display the active MCP model, effort, bound `conversation_id`, and all selectable MCP models (`carbon`, `neon`, `hydrogen`, `auto`) + effort tiers (`auto`, `low`, `medium`, `high`, `max`).
   - For `status` or `models`, call `agx_mcp_model(session_key=...)` without mutating state and print the table of selectable models and active binding.

2. **Switch model / effort inside Gemini MCP** (`/gemini-mcp model <model> [effort]`, or shorthand `/gemini-mcp <carbon|neon|hydrogen|auto|carbon-max|neon-xhigh> [auto|low|medium|high|max]`):
   - Call `agx_mcp_model(session_key=..., model=<model>, effort=<effort>, relay_enabled=True)`.
   - Confirm the newly active MCP model + effort and note that the existing remote `conversation_id` context is preserved.

3. **Enable / Reset / Bind / Disable Relay Mode**:
   - `/gemini-mcp on [model] [effort]`: call `agx_mcp_model(session_key=..., relay_enabled=True, model=..., effort=...)`. From this point on, every subsequent turn in this conversation is forwarded through `agx_relay_chat`.
   - `/gemini-mcp bind <c_xxx|url|share_link>`: call `agx_mcp_model(session_key=..., relay_enabled=True, bind_conversation=...)` to continue an existing Gemini Web conversation inside this chat.
   - `/gemini-mcp reset`: call `agx_mcp_model(session_key=..., reset_context=True)` to start a clean remote Gemini Web context while keeping the selected MCP model.
   - `/gemini-mcp off`: call `agx_mcp_model(session_key=..., relay_enabled=False)` to exit MCP relay mode and return subsequent turns to the host model.

4. **Inline Prompt Forwarding** (`/gemini-mcp <your question or task>`):
   - Enable `relay_enabled=True` and immediately forward the prompt via `agx_relay_chat(session_key=..., relay_enabled=True, prompt=..., wait_seconds=25)` (if ` prior_context` exists from earlier non-MCP turns in this chat and `conversation_id` was empty, include a concise summary in `prior_context`).
"""


def _plugin_staging_dir() -> Path:
    return ga.BASE_DIR / "plugins" / PLUGIN_NAME


def materialize_antigravity_plugin(out_dir: Path | None = None) -> Path:
    """在本地生成完整符合 `agy plugin validate --strict` 规范的 `agx-relay` 插件目录。"""
    root = out_dir or _plugin_staging_dir()
    if root.exists():
        shutil.rmtree(root)
    (root / "assets").mkdir(parents=True, exist_ok=True)
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "agents").mkdir(parents=True, exist_ok=True)
    (root / "skills" / "gemini-mcp").mkdir(parents=True, exist_ok=True)

    manifest = {
        "name": PLUGIN_NAME,
        "displayName": "AGX MCP Forwarder",
        "version": PLUGIN_VERSION,
        "description": (
            "Select gemini-mcp in /agents or run /gemini-mcp so the primary agent forwards conversation context "
            "through Gemini Web MCP (4 Carbon / 4 Neon / 4 Hydrogen) with live in-MCP model selection."
        ),
        "logo": "assets/logo.svg",
        "author": {"name": "agx"},
        "suggestedPrompts": [
            "/gemini-mcp on carbon max",
            "/gemini-mcp models",
            "/gemini-mcp neon max",
        ],
    }
    (root / "plugin.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "assets" / "logo.svg").write_text(_PLUGIN_LOGO_SVG, encoding="utf-8")
    (root / "README.md").write_text(
        "# AGX MCP Forwarder\n\n"
        "Turns the host primary agent into a lightweight forwarder backed by Gemini Web MCP (`agx mcp-serve`), "
        "preserving continuous remote conversation context and supporting live MCP model switching (`4 Carbon`, `4 Neon`, `4 Hydrogen`).\n\n"
        "- Select `gemini-mcp` (or `gemini-mcp-carbon` / `gemini-mcp-neon` / `gemini-mcp-hydrogen`) in `/agents`.\n"
        "- Or run `/gemini-mcp on`, `/gemini-mcp models`, `/gemini-mcp neon max`, `/gemini-mcp off` in any chat.\n",
        encoding="utf-8",
    )

    mcp_cfg = {
        "mcpServers": {
            "gemini": {
                "command": "python3",
                "args": ["-B", "${PLUGIN_ROOT}/scripts/mcp_entry.py"],
            }
        }
    }
    (root / "mcp_config.json").write_text(json.dumps(mcp_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    hooks_cfg = {
        "gemini-mcp-relay": {
            "enabled": True,
            "PreInvocation": [
                {
                    "type": "command",
                    "command": "python3 -B ./scripts/pre_invocation.py",
                    "timeout": 5,
                }
            ],
        }
    }
    (root / "hooks.json").write_text(json.dumps(hooks_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    entry_py = root / "scripts" / "mcp_entry.py"
    entry_py.write_text(_MCP_ENTRY_SCRIPT, encoding="utf-8")
    os.chmod(entry_py, 0o755)

    hook_py = root / "scripts" / "pre_invocation.py"
    hook_py.write_text(_PRE_INVOCATION_SCRIPT, encoding="utf-8")
    os.chmod(hook_py, 0o755)

    for ag_name, ag_desc, p_mdl, p_eff in RELAY_AGENT_VARIANTS:
        (root / "agents" / f"{ag_name}.md").write_text(
            _build_antigravity_agent_md(ag_name, ag_desc, p_mdl, p_eff),
            encoding="utf-8",
        )

    (root / "skills" / "gemini-mcp" / "SKILL.md").write_text(_GEMINI_MCP_SKILL_MD, encoding="utf-8")
    return root


def install_antigravity_plugin(plugin_dir: Path) -> tuple[bool, str]:
    """调用 `agy plugin validate --strict` 与 `agy plugin install` 安装插件（不碰任何用户手写配置文件）。"""
    agy_bin = mb._resolve_real_binary("agy")
    if not agy_bin:
        return False, "未在 PATH 中检测到 `agy` CLI；插件包已生成至 " + str(plugin_dir)

    val_proc = subprocess.run(
        [agy_bin, "plugin", "validate", "--strict", str(plugin_dir)],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    if val_proc.returncode != 0:
        detail = (val_proc.stderr or val_proc.stdout or "").strip()
        return False, f"插件严格校验未通过: {detail}"

    # 若旧版已安装，先卸载再安装最新包以确保脚本与 Agent 定义同步刷新
    subprocess.run(
        [agy_bin, "plugin", "uninstall", PLUGIN_NAME],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    ins_proc = subprocess.run(
        [agy_bin, "plugin", "install", str(plugin_dir)],
        capture_output=True,
        text=True,
        timeout=25,
        check=False,
    )
    if ins_proc.returncode != 0:
        detail = (ins_proc.stderr or ins_proc.stdout or "").strip()
        return False, f"`agy plugin install` 失败: {detail}"

    subprocess.run(
        [agy_bin, "plugin", "enable", PLUGIN_NAME],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    return True, f"已安装并启用 Antigravity 插件 `{PLUGIN_NAME}`（含 `/agents` 4 个 `gemini-mcp*` 主 Agent、`/gemini-mcp` 命令与持久转发钩子）"


def uninstall_antigravity_plugin() -> tuple[bool, str]:
    agy_bin = mb._resolve_real_binary("agy")
    if not agy_bin:
        return False, "未在 PATH 中检测到 `agy` CLI。"
    proc = subprocess.run(
        [agy_bin, "plugin", "uninstall", PLUGIN_NAME],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if proc.returncode == 0:
        return True, f"已从 Antigravity 卸载插件 `{PLUGIN_NAME}`。"
    return False, (proc.stderr or proc.stdout or "插件未安装").strip()


def install_claude_code_agents(
    *,
    claude_home: Path | None = None,
    claude_json_path: Path | None = None,
    merge_mcp: bool = True,
) -> list[Path]:
    """为 Claude Code 安装 `~/.claude/agents/gemini-mcp*.md` 与 `~/.claude/commands/gemini-mcp.md`（仅新建专属文件）。"""
    c_dir = claude_home or (Path.home() / ".claude")
    agents_dir = c_dir / "agents"
    cmds_dir = c_dir / "commands"
    agents_dir.mkdir(parents=True, exist_ok=True)
    cmds_dir.mkdir(parents=True, exist_ok=True)

    written: list[Path] = []
    for ag_name, ag_desc, p_mdl, p_eff in RELAY_AGENT_VARIANTS:
        p = agents_dir / f"{ag_name}.md"
        mb._atomic_write_user_config(
            p,
            _build_claude_agent_md(ag_name, ag_desc, p_mdl, p_eff),
            mode=0o644,
            enforce_mode=False,
        )
        written.append(p)

    cmd_p = cmds_dir / "gemini-mcp.md"
    cmd_content = (
        "---\n"
        'description: "Switch or forward conversation turns through Gemini Web MCP (4 Carbon / Neon / Hydrogen)"\n'
        'argument-hint: "[on|off|models|reset|carbon|neon|hydrogen] [auto|low|medium|high|max]"\n'
        "---\n\n"
        "User invoked `/gemini-mcp $ARGUMENTS`.\n\n"
        + _GEMINI_MCP_SKILL_MD.split("---\n\n", 1)[-1]
    )
    mb._atomic_write_user_config(cmd_p, cmd_content, mode=0o644, enforce_mode=False)
    written.append(cmd_p)

    if merge_mcp:
        cj = claude_json_path or (Path.home() / ".claude.json")
        data: dict[str, Any] = {}
        if cj.exists():
            raw = cj.read_text(encoding="utf-8").strip()
            if raw:
                loaded = json.loads(raw)
                if not isinstance(loaded, dict):
                    raise ValueError(f"{cj} 顶层不是 JSON 对象，已中止写入以保护原文件。")
                data = loaded
        mcp_servers = data.get("mcpServers")
        already = isinstance(mcp_servers, dict) and "agx" in mcp_servers
        if not already:
            mb._backup_file_0600(cj, skip_if_exists=True)
            if not isinstance(mcp_servers, dict):
                mcp_servers = {}
                data["mcpServers"] = mcp_servers
            agx_exe = shutil.which("agx") or str(Path.home() / ".local" / "bin" / "agx")
            mcp_servers["agx"] = {"command": agx_exe, "args": ["mcp-serve"]}
            mb._atomic_write_user_config(cj, json.dumps(data, ensure_ascii=False, indent=2) + "\n", mode=0o600, enforce_mode=True)
            written.append(cj)

    return written


def uninstall_claude_code_agents(
    *,
    claude_home: Path | None = None,
) -> list[Path]:
    c_dir = claude_home or (Path.home() / ".claude")
    removed: list[Path] = []
    for ag_name, _, _, _ in RELAY_AGENT_VARIANTS:
        p = c_dir / "agents" / f"{ag_name}.md"
        if p.is_file():
            p.unlink()
            removed.append(p)
    cmd_p = c_dir / "commands" / "gemini-mcp.md"
    if cmd_p.is_file():
        cmd_p.unlink()
        removed.append(cmd_p)
    return removed


def _cmd_mcp_agent(args: argparse.Namespace) -> int:
    pal = ga.get_palette(args)
    action = args.agent_action
    target = args.target

    if action == "build":
        out_p = Path(args.output).expanduser().resolve() if args.output else None
        built = materialize_antigravity_plugin(out_p)
        print(pal.ok(f"✓ 已生成插件包目录: {built}"))
        return 0

    if action == "install":
        ok_any = False
        if target in ("all", "agy"):
            p_dir = materialize_antigravity_plugin()
            ok, msg = install_antigravity_plugin(p_dir)
            if ok:
                print(pal.ok(f"✓ {msg}"))
                ok_any = True
            elif target == "agy":
                print(pal.error(msg), file=sys.stderr)
                return 1
            else:
                print(pal.warn(f"• Antigravity: {msg}"))

        if target in ("all", "claude"):
            try:
                files = install_claude_code_agents(merge_mcp=not bool(args.no_mcp_merge))
                print(pal.ok(f"✓ 已为 Claude Code 安装 `/agents` (`gemini-mcp*`) 与 `/gemini-mcp` 命令 ({len(files)} 个文件)"))
                ok_any = True
            except Exception as exc:  # noqa: BLE001
                if target == "claude":
                    print(pal.error(f"Claude Code 安装失败: {exc}"), file=sys.stderr)
                    return 1
                print(pal.warn(f"• Claude Code: {exc}"))

        print("")
        print(pal.header("使用方式（主 Agent 纯转发 + MCP 内自由选模型）"))
        print("  1. 选为主 Agent（推荐先将宿主 `/model` 设为 Hydrogen / Haiku 省配额）：")
        print("     • Antigravity CLI / App / IDE: 输入 `/agents` 选择 `gemini-mcp`（或 `agy --agent gemini-mcp`）")
        print("     • Claude Code:                输入 `/agents` 选择 `gemini-mcp`（或 `claude --agent gemini-mcp`）")
        print("  2. 在任意普通对话中一键开启 / 在 MCP 内切换模型（上下文全程保持在同一条远端会话）：")
        print("     • `/gemini-mcp on carbon max`  开启当前会话持久 MCP 转发并设为 4 Carbon (Deep Think)")
        print("     • `/gemini-mcp models`         查看 Gemini MCP 内全部可选模型与当前绑定会话 ID")
        print("     • `/gemini-mcp neon max`       会话中途无损切换到 4 Neon (Extra High)")
        print("     • `/gemini-mcp hydrogen`       会话中途无损切换到 4 Hydrogen")
        print("     • `/gemini-mcp off`            关闭当前会话的 MCP 转发，恢复宿主模型直答")
        return 0 if ok_any else 1

    if action == "uninstall":
        if target in ("all", "agy"):
            ok, msg = uninstall_antigravity_plugin()
            print(pal.ok(f"✓ {msg}") if ok else pal.meta(f"• Antigravity: {msg}"))
        if target in ("all", "claude"):
            removed = uninstall_claude_code_agents()
            print(pal.ok(f"✓ 已移除 Claude Code `gemini-mcp` 文件 ({len(removed)} 个)"))
        return 0

    # status
    p_dir = _plugin_staging_dir()
    print(pal.header("agx MCP 主 Agent 转发器状态"))
    agy_bin = mb._resolve_real_binary("agy")
    if agy_bin:
        proc = subprocess.run([agy_bin, "plugin", "list"], capture_output=True, text=True, timeout=10, check=False)
        out_txt = proc.stdout or ""
        matched_line = next((ln for ln in out_txt.splitlines() if PLUGIN_NAME in ln), "")
        if not matched_line:
            st_badge = pal.warn("未安装")
        elif "disabled" in matched_line.lower():
            st_badge = pal.warn("已安装但已禁用 (运行 `agy plugin enable agx-relay` 启用)")
        else:
            st_badge = pal.ok("已安装并启用")
        print(f"Antigravity 插件 (`{PLUGIN_NAME}`): {st_badge} (本地模板: {p_dir})")
    else:
        print(f"Antigravity CLI: {pal.meta('未检测到')}")
    c_agent = Path.home() / ".claude" / "agents" / "gemini-mcp.md"
    print(f"Claude Code Agent (`gemini-mcp`): {pal.ok('已安装') if c_agent.is_file() else pal.warn('未安装')} ({c_agent})")
    return 0


def register_mcp_agent_subparser(
    subparsers: argparse._SubParsersAction[Any],
    add_color_fn: Callable[[argparse.ArgumentParser], None],
) -> None:
    """向主 CLI 注册 `mcp-agent` 子命令。"""
    p_ma = subparsers.add_parser(
        "mcp-agent",
        allow_abbrev=False,
        help="安装 `gemini-mcp` 主 Agent 透明上下文转发插件与 `/gemini-mcp` 模型切换命令（Antigravity & Claude Code）",
    )
    p_ma.add_argument(
        "agent_action",
        nargs="?",
        default="status",
        choices=("install", "uninstall", "status", "build"),
        help="执行动作: install(安装) / uninstall(卸载) / status(状态) / build(仅导出插件目录)",
    )
    p_ma.add_argument(
        "--target",
        choices=("all", "agy", "claude"),
        default="all",
        help="目标宿主环境（默认 all 同时安装到 Antigravity 与 Claude Code）",
    )
    p_ma.add_argument("--output", default="", help="配合 build 指定插件输出目录")
    p_ma.add_argument("--no-mcp-merge", action="store_true", help="安装 Claude Code Agent 时不修改 ~/.claude.json")
    add_color_fn(p_ma)
    p_ma.set_defaults(func=_cmd_mcp_agent)
