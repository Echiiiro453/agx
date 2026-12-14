#!/usr/bin/env python3
"""零依赖的 DevTools/CDP Cookie 续期模块（Windows App-Bound Encryption 场景）。

背景：Windows 上 Chromium 127+ 的 App-Bound Encryption 使第三方进程无法解密本地
Cookies 数据库（chrome_cookie.py 的浏览器扫描仅支持 macOS/Linux），Google 会话
轮换过期（1061）后只能手工重新导入。本模块改走浏览器官方 DevTools 协议 (CDP)。

信任链设计（不存在“对固定端口的无鉴别连接”，回应安全审计要点）：
1. 以 `--remote-debugging-port=0` 启动专用 Profile 的浏览器：端口由内核在浏览器
   自己 bind 的瞬间分配（无 TOCTOU 竞争窗口），真实端口从浏览器 stderr 的
   `DevTools listening on ws://127.0.0.1:<port>/...` 行读取；我们只连接“自己刚
   启动、自己持有进程句柄”的浏览器实例，绝不连接任何既有端口。
2. 显式 `--remote-debugging-address=127.0.0.1`（仅回环监听）；连接前经
   `http://127.0.0.1:<port>/json/version` 鉴别端点：`webSocketDebuggerUrl`
   必须为 `ws://127.0.0.1:<port>/...`（拒绝任何其他主机/端口），`Browser` 字段
   必须属于 Chromium 家族；浏览器进程必须仍在运行（proc.poll() is None）。
3. 专用 `--user-data-dir`（`<BASE_DIR>/cdp-profile`）：Chromium M136+ 禁止默认
   Profile 开启调试端口，专用 Profile 是官方允许的自动化形态；创建后立即以
   icacls 收紧为当前用户独享（复用 agx_cli._tighten_win32_user_acl）。
4. 无头访问 gemini.google.com（而非空白页）：页面加载过程中的 Set-Cookie 会刷新
   __Secure-1PSIDTS，因此每次采集得到的都是新鲜令牌，会话可长期保活。
5. 浏览器实例短生命周期：采集完成立即 terminate，调试端口只在数秒内存在，
   `--cdp-login` 等待登录结束后同样终止进程（端口随之关闭）。

安全与隐私边界契约（与 chrome_cookie.py 相同）：
1. 仅读取/写回 `.google.com` 域的 Google 登录态白名单键，物理上绝不触碰任何其他
   网站 Cookie。
2. 零第三方依赖：自带最小 RFC6455 WebSocket 客户端（握手 + 客户端掩码帧 +
   分片重组 + ping/pong + 8 MiB 消息/帧长度上限），HTTP 探测走 urllib 并显式
   禁用代理、仅访问字面量 127.0.0.1（无任何用户可控 URL，杜绝本地 SSRF）。
3. 浏览器可执行文件发现一律使用 `shutil.which` 或显式绝对路径，绝不手工遍历
   $PATH（规避 CWE-426 可执行文件搜索劫持）。
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

import i18n

AUTO_REFRESH_LOCK = threading.Lock()
_LAST_AUTO_REFRESH_TS = 0.0
_MIN_REFRESH_INTERVAL_SEC = 10.0

DEFAULT_LOGIN_URL = "https://gemini.google.com/app"
_CDP_CONNECT_TIMEOUT_SEC = 25.0
_MAX_MESSAGE_BYTES = 8 * 1024 * 1024  # 单条 WebSocket 消息/帧长度上限（Storage.getCookies 远小于此）

_DEVTOOLS_WS_RE = re.compile(r"DevTools listening on ws://(?P<host>[^\s:/]+):(?P<port>\d+)/")

# 本机 Chromium 系浏览器候选（按优先级探测，首个存在者生效）。
# 元组: (family, 显式绝对路径候选, PATH 命令名候选)
_BROWSER_CANDIDATES: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    (
        "brave",
        (
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
            r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ),
        ("brave-browser", "brave"),
    ),
    (
        "chrome",
        (
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ),
        ("google-chrome", "google-chrome-stable", "chrome"),
    ),
    (
        "edge",
        (
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ),
        ("microsoft-edge", "microsoft-edge-stable"),
    ),
    (
        "chromium",
        (
            r"C:\Program Files\Chromium\Application\chrome.exe",
            r"%LOCALAPPDATA%\Chromium\Application\chrome.exe",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ),
        ("chromium", "chromium-browser"),
    ),
)

# /json/version 的 Browser 字段可接受的家族凭证（均为 Chromium 家族）。
_BROWSER_FIELD_TOKENS: tuple[str, ...] = ("Chrome/", "Chromium/", "Brave/", "Edge/", "Edg/")


def _find_browser_exe() -> tuple[str, str]:
    """探测本机可用的 Chromium 系浏览器，返回 (exe_path, family)。

    显式绝对路径直接存在性检查；裸命令名一律经 `shutil.which` 解析（绝不手工
    遍历 $PATH，规避 CWE-426 可执行文件搜索劫持）。
    """
    import os

    for family, abs_candidates, path_names in _BROWSER_CANDIDATES:
        for cand in abs_candidates:
            expanded = os.path.expandvars(cand)
            if Path(expanded).is_file():
                return expanded, family
        for name in path_names:
            found = shutil.which(name)
            if found and Path(found).is_file():
                return found, family
    raise RuntimeError(i18n.tr("未找到本机 Brave/Chrome/Edge/Chromium 浏览器，无法进行 CDP 续期。"))


def _default_profile_dir() -> Path:
    import agx_cli as ga

    return Path(ga.BASE_DIR) / "cdp-profile"


def _ensure_profile_dir() -> Path:
    prof = _default_profile_dir()
    if not prof.is_dir():
        prof.mkdir(parents=True, exist_ok=True)
        import agx_cli as ga

        if sys.platform == "win32":
            ga._tighten_win32_user_acl(prof)
        else:
            import os

            try:
                os.chmod(prof, 0o700)
            except OSError:
                pass
    return prof


def cdp_profile_exists() -> bool:
    """专用 Profile 是否已被创建过（即用户至少完成过一次 `agx login --cdp-login`）。"""
    prof = _default_profile_dir()
    return prof.is_dir() and ((prof / "Local State").is_file() or (prof / "Default").is_dir())


def _read_devtools_port(proc: subprocess.Popen[Any], timeout: float = _CDP_CONNECT_TIMEOUT_SEC) -> int:
    """从浏览器 stderr 读取 DevTools 实际监听端口（--remote-debugging-port=0 由内核在 bind 时分配）。

    后台线程持续排空 stderr 防止管道写满阻塞浏览器；读到 `DevTools listening on
    ws://<host>:<port>/` 行即记录端口。主机非 127.0.0.1 或读取失败立即抛错
    （不信任该实例）。
    """
    box: dict[str, Any] = {}
    done = threading.Event()

    def _reader() -> None:
        try:
            stream = proc.stderr
            if stream is None:
                return
            for raw in stream:
                if done.is_set():
                    continue  # 已捕获端口；继续排空管道防止浏览器阻塞
                line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
                m = _DEVTOOLS_WS_RE.search(line)
                if m:
                    box["host"] = m.group("host")
                    box["port"] = int(m.group("port"))
                    done.set()
        except Exception:  # noqa: BLE001
            pass
        finally:
            done.set()  # EOF / 异常同样解除等待（浏览器可能已退出）

    threading.Thread(target=_reader, daemon=True).start()
    if not done.wait(timeout):
        raise RuntimeError(i18n.tr("CDP 调试端口协商失败：未能从浏览器 stderr 获取 DevTools 监听端口。"))
    if "port" not in box:
        if proc.poll() is not None:
            raise RuntimeError(
                i18n.tr("CDP 浏览器进程启动失败（未输出 DevTools 监听信息即退出；可能是同 Profile 的浏览器实例已在运行）。")
            )
        raise RuntimeError(i18n.tr("CDP 调试端口协商失败：未能从浏览器 stderr 获取 DevTools 监听端口。"))
    if str(box.get("host")) != "127.0.0.1":
        raise RuntimeError(i18n.tr("CDP 浏览器调试端口绑定了非 127.0.0.1 地址，已拒绝连接。"))
    return int(box["port"])


def _http_get_json(port: int, timeout: float = 3.0) -> dict[str, Any]:
    url = f"http://127.0.0.1:{port}/json/version"
    req = urllib.request.Request(url, method="GET")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 显式绕过系统代理
    with opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _verify_devtools_endpoint(port: int, proc: subprocess.Popen[Any] | None) -> dict[str, Any]:
    """鉴别 127.0.0.1:<port> 上确为我们刚启动的 Chromium DevTools 端点。

    校验：ws URL 必须为 ws://127.0.0.1:<port>/...；Browser 字段必须含 Chromium
    家族凭证；若持有进程句柄则要求进程仍存活。任一不满足即抛错（不信任该端点）。
    """
    version = _http_get_json(port)
    ws_url = str(version.get("webSocketDebuggerUrl") or "")
    if not ws_url.startswith(f"ws://127.0.0.1:{port}/"):
        raise RuntimeError(i18n.tr(f"DevTools 端点鉴别失败：webSocketDebuggerUrl 非预期 ({ws_url[:60]})。"))
    browser_field = str(version.get("Browser") or "")
    if not any(tok in browser_field for tok in _BROWSER_FIELD_TOKENS):
        raise RuntimeError(i18n.tr(f"DevTools 端点鉴别失败：Browser 字段非 Chromium 家族 ({browser_field[:60]})。"))
    if proc is not None and proc.poll() is not None:
        raise RuntimeError(i18n.tr("CDP 浏览器进程已提前退出。"))
    return version


def _wait_for_devtools(port: int, proc: subprocess.Popen[Any] | None, timeout: float = _CDP_CONNECT_TIMEOUT_SEC) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_exc: Exception | None = None
    while time.monotonic() < deadline:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(i18n.tr("CDP 浏览器进程启动失败（未输出 DevTools 监听信息即退出；可能是同 Profile 的浏览器实例已在运行）。"))
        try:
            return _verify_devtools_endpoint(port, proc)
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            time.sleep(0.25)
    raise RuntimeError(str(last_exc) or i18n.tr("CDP 端口未就绪。"))


# ---------------------------------------------------------------------------
# 最小 RFC6455 WebSocket 客户端（仅满足 CDP 请求/响应所需；带长度上限）
# ---------------------------------------------------------------------------


class WsClient:
    def __init__(self, ws_url: str, timeout: float = 15.0) -> None:
        assert ws_url.startswith("ws://"), ws_url
        rest = ws_url[len("ws://"):]
        host_port, _, path = rest.partition("/")
        self._host, _, self._port_s = host_port.partition(":")
        self._path = "/" + path
        self._sock = socket.create_connection(
            (self._host, int(self._port_s or 80)), timeout=timeout
        )
        self._handshake()

    def _handshake(self) -> None:
        key = secrets.token_bytes(16)
        import base64

        req = (
            f"GET {self._path} HTTP/1.1\r\n"
            f"Host: {self._host}:{self._port_s}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {base64.b64encode(key).decode('ascii')}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(req.encode("ascii"))
        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = self._sock.recv(1)
            if not chunk:
                raise ConnectionError(i18n.tr("WebSocket 握手中断"))
            buf += chunk
        head = bytes(buf).decode("latin-1", errors="replace")
        if " 101 " not in head.splitlines()[0]:
            raise RuntimeError(i18n.tr(f"WebSocket 握手被拒绝: {head.splitlines()[0][:120]}"))

    @staticmethod
    def _read_exact(sock: socket.socket, n: int) -> bytes:
        if n > _MAX_MESSAGE_BYTES:
            raise RuntimeError(i18n.tr(f"WebSocket 帧长度超限 ({n} > {_MAX_MESSAGE_BYTES})，已拒绝。"))
        buf = bytearray()
        while len(buf) < n:
            chunk = sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError(i18n.tr("WebSocket 连接关闭"))
            buf += chunk
        return bytes(buf)

    def _send_frame(self, payload: bytes, opcode: int = 0x1) -> None:
        # 客户端帧必须掩码 (RFC6455 §5.3)
        header = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        mask = secrets.token_bytes(4)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(bytes(header) + masked)

    def _recv_frame(self) -> tuple[bool, int, bytes]:
        b1, b2 = self._read_exact(self._sock, 2)
        fin = bool(b1 & 0x80)
        opcode = b1 & 0x0F
        masked = bool(b2 & 0x80)
        length = b2 & 0x7F
        if length == 126:
            length = struct.unpack(">H", self._read_exact(self._sock, 2))[0]
        elif length == 127:
            length = struct.unpack(">Q", self._read_exact(self._sock, 8))[0]
        mask = self._read_exact(self._sock, 4) if masked else None
        payload = self._read_exact(self._sock, length) if length else b""
        if mask:
            payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        return fin, opcode, payload

    def recv_message(self, deadline: float | None = None) -> str | None:
        """读取一条完整消息（分片重组 / ping→pong / close；总长度受上限保护）。"""
        frags: list[bytes] = []
        total = 0
        while True:
            if deadline is not None:
                self._sock.settimeout(max(0.5, deadline - time.monotonic()))
            fin, opcode, payload = self._recv_frame()
            if opcode == 0x8:  # close
                try:
                    self._send_frame(payload[:2], opcode=0x8)
                except Exception:  # noqa: BLE001
                    pass
                return None
            if opcode == 0x9:  # ping → pong
                try:
                    self._send_frame(payload, opcode=0xA)
                except Exception:  # noqa: BLE001
                    pass
                continue
            if opcode in (0x1, 0x2, 0x0):  # text / binary / continuation
                total += len(payload)
                if total > _MAX_MESSAGE_BYTES:
                    raise RuntimeError(i18n.tr(f"WebSocket 消息总长度超限 ({total} > {_MAX_MESSAGE_BYTES})，已拒绝。"))
                frags.append(payload)
                if fin:
                    data = b"".join(frags)
                    return data.decode("utf-8", errors="replace")
            # 0xA (pong) 等控制帧：忽略

    def call(self, msg_id: int, method: str, params: dict[str, Any] | None = None, timeout: float = 20.0) -> dict[str, Any]:
        self._send_frame(json.dumps({"id": msg_id, "method": method, "params": params or {}}).encode("utf-8"))
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(i18n.tr(f"CDP 调用超时: {method}"))
            data = self.recv_message(deadline=deadline)
            if data is None:
                raise ConnectionError(i18n.tr("CDP WebSocket 连接关闭"))
            obj = json.loads(data)
            if obj.get("id") == msg_id:
                if "error" in obj:
                    raise RuntimeError(i18n.tr(f"CDP 错误: {json.dumps(obj['error'], ensure_ascii=False)[:300]}"))
                return obj.get("result") or {}
            # 事件通知：忽略

    def close(self) -> None:
        try:
            self._sock.close()
        except Exception:  # noqa: BLE001
            pass


# ---------------------------------------------------------------------------
# 采集与引导
# ---------------------------------------------------------------------------


def _launch_browser(
    *,
    profile_dir: Path,
    headless: bool,
    login_url: str,
) -> tuple[subprocess.Popen[Any], int]:
    """启动专用 Profile 浏览器并返回 (进程句柄, DevTools 端口)。

    `--remote-debugging-port=0`：端口由内核在浏览器自身 bind 时分配（无 TOCTOU
    竞争窗口），真实端口从 stderr 读取；`--remote-debugging-address=127.0.0.1`
    显式钉死仅回环监听。调用方负责在结束时 terminate 进程（端口随之关闭）。
    """
    exe, _family = _find_browser_exe()
    args = [
        exe,
        f"--user-data-dir={profile_dir}",
        "--remote-debugging-port=0",
        "--remote-debugging-address=127.0.0.1",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    if headless:
        args.append("--headless")
    # 访问 gemini.google.com（而非空白页）正是会话保活的关键：
    # 页面加载过程会触发 __Secure-1PSIDTS 的 Set-Cookie 轮换。
    args.append(login_url)
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    port = _read_devtools_port(proc)
    return proc, port


def _filter_session_cookies(raw_cookies: list[dict[str, Any]]) -> tuple[dict[str, str], list[str]]:
    from chrome_cookie import CORE_REQUIRED_KEYS, GOOGLE_COOKIE_WHITELIST

    def is_google_domain(domain: str) -> bool:
        d = str(domain or "").lower().lstrip(".")
        return d == "google.com" or d.endswith(".google.com")

    def is_expired(item: dict[str, Any]) -> bool:
        # CDP expires 为秒级时间戳；0 / -1 表示会话 Cookie（保留）
        exp = float(item.get("expires") or 0)
        return exp > 0 and exp <= time.time()

    usable = [
        c
        for c in raw_cookies
        if c.get("name") in GOOGLE_COOKIE_WHITELIST
        and is_google_domain(str(c.get("domain") or ""))
        and str(c.get("value") or "")
        and not is_expired(c)
    ]
    # 优先域通配 (.google.com) 条目，其余按出现顺序后者覆盖
    usable.sort(key=lambda c: 0 if str(c.get("domain") or "").startswith(".") else 1)
    jar: dict[str, str] = {}
    for c in usable:
        jar[str(c["name"])] = str(c["value"])
    missing = sorted(k for k in CORE_REQUIRED_KEYS if k not in jar)
    return jar, missing


def harvest_cookies_via_cdp(
    *,
    port: int,
    proc: subprocess.Popen[Any],
    settle_seconds: float = 8.0,
    ws_timeout: float = 30.0,
) -> dict[str, Any]:
    """从已启动并完成鉴别的专用 Profile 浏览器读取 Google 白名单会话 Cookie。

    调用方负责启动浏览器（含端口协商）并传入进程句柄；本函数等待页面加载
    （触发 __Secure-1PSIDTS 轮换）后经 Storage.getCookies 采集。不负责清理进程。
    """
    version = _wait_for_devtools(port, proc)
    ws = WsClient(str(version.get("webSocketDebuggerUrl") or ""))
    try:
        if settle_seconds > 0:
            # 等待首屏加载完成，保证拿到的是刚轮换的新令牌
            time.sleep(settle_seconds)
        result = ws.call(1, "Storage.getCookies", {}, timeout=ws_timeout)
    finally:
        ws.close()
    jar, missing = _filter_session_cookies(list(result.get("cookies") or []))
    if missing:
        raise RuntimeError(
            i18n.tr(f"专用 Profile 中缺少核心 Google 会话键 ({', '.join(missing)})：请先执行 `agx login --cdp-login` 完成一次登录。")
        )
    cookie_str = "; ".join(f"{k}={v}" for k, v in jar.items())
    return {"cookie_str": cookie_str, "keys": jar, "browser": str(version.get("Browser") or "chromium")}


def _harvest_with_fresh_browser(*, headless: bool, settle_seconds: float = 8.0) -> dict[str, Any]:
    """标准采集流程：启动专用 Profile 浏览器（端口协商 + 鉴别）→ 采集 → 终止。"""
    prof = _ensure_profile_dir()
    proc, port = _launch_browser(profile_dir=prof, headless=headless, login_url=DEFAULT_LOGIN_URL)
    try:
        return harvest_cookies_via_cdp(port=port, proc=proc, settle_seconds=settle_seconds)
    finally:
        time.sleep(0.2)
        try:
            proc.terminate()
        except Exception:  # noqa: BLE001
            pass


def bootstrap_cdp_login(
    *,
    palette: Any = None,
    quiet: bool = False,
    auto_refresh: bool = True,
    show_browser: bool = False,
) -> tuple[bool, str, dict[str, Any]]:
    """CDP 一键续期/首次登录入口（`agx login --cdp` / `--cdp-login`）。"""
    import agx_cli as ga

    pal = palette or ga.AnsiPalette("auto")

    def _say(msg: str) -> None:
        if not quiet:
            print(msg, flush=True)

    if show_browser:
        # 首次登录：可见窗口 + 临时随机端口，轮询等待用户完成 Google 登录（最长 5 分钟）
        _say(pal.meta(i18n.tr("已打开专用 Profile 浏览器窗口（临时随机调试端口，仅监听 127.0.0.1），请在其中登录 Google 账号（完成后自动采集，最长等待 5 分钟）...")))
        prof = _ensure_profile_dir()
        proc, port = _launch_browser(profile_dir=prof, headless=False, login_url=DEFAULT_LOGIN_URL)
        deadline = time.monotonic() + 300
        try:
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    _say(pal.warn(i18n.tr("浏览器窗口已被关闭，中止等待。")))
                    return False, "", {}
                try:
                    result = harvest_cookies_via_cdp(port=port, proc=proc, settle_seconds=0.0, ws_timeout=10.0)
                except Exception:  # noqa: BLE001
                    time.sleep(3.0)
                    continue
                _say(pal.ok(i18n.tr(f"检测到有效 Google 会话 ({len(result['keys'])} 个键)，正在写回并同步...")))
                return _write_and_sync(result, auto_refresh=auto_refresh, pal=pal, quiet=quiet)
            _say(pal.warn(i18n.tr("等待登录超时（5 分钟）。")))
            return False, "", {}
        finally:
            time.sleep(0.5)
            try:
                proc.terminate()
            except Exception:  # noqa: BLE001
                pass

    _say(pal.meta(i18n.tr("正在通过 DevTools/CDP 无头续期专用 Profile 的 Google 会话 (仅读写 .google.com 白名单键)...")))
    try:
        result = _harvest_with_fresh_browser(headless=True)
    except Exception as exc:  # noqa: BLE001
        _say(pal.warn(i18n.tr(f"CDP 采集失败: {exc}")))
        return False, "", {}
    return _write_and_sync(result, auto_refresh=auto_refresh, pal=pal, quiet=quiet)


def _write_and_sync(
    result: dict[str, Any], *, auto_refresh: bool, pal: Any, quiet: bool
) -> tuple[bool, str, dict[str, Any]]:
    """写回 cookie.txt → 同步 → 绑定 cookie_source(mode=cdp)。"""
    import agx_cli as ga

    ga.write_secret_file(ga.COOKIE_FILE, result["cookie_str"] + "\n")
    prev_au = str((ga.load_state() or {}).get("authuser") or "").strip() or None
    state = ga.perform_sync(allow_unauth=False, quiet=quiet, authuser_override=prev_au)
    if state.get("logged_in"):
        if auto_refresh:
            with ga._state_flock():
                disk = ga.load_state() or state
                disk["cookie_source"] = {
                    "mode": "cdp",
                    "browser": result.get("browser") or "chromium",
                    "profile_id": "cdp-profile",
                    "refreshed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
                ga.save_state(disk)
                state["cookie_source"] = disk["cookie_source"]
        if not quiet:
            print(pal.ok(i18n.tr("已通过 CDP 续期 Google 会话：后续 Cookie 轮换过期将后台自动重连。")), flush=True)
        return True, result["cookie_str"], state
    return False, "", {}


def try_auto_refresh_from_cdp(state: dict[str, Any]) -> tuple[bool, str, dict[str, Any]]:
    """Cookie 轮换过期（1061）时的 CDP 后台无感续期入口（Windows 自动自愈）。"""
    global _LAST_AUTO_REFRESH_TS
    src = state.get("cookie_source")
    if not isinstance(src, dict) or src.get("mode") != "cdp":
        # 未显式绑定 CDP 时仅在 Windows 兜底（macOS/Linux 有原生浏览器扫描，不越俎代庖），
        # 且要求专用 Profile 已存在，避免为从未使用过 --cdp-login 的用户拉起浏览器。
        if sys.platform != "win32" or not cdp_profile_exists():
            return False, "", state

    with AUTO_REFRESH_LOCK:
        now = time.monotonic()
        if (now - _LAST_AUTO_REFRESH_TS) < _MIN_REFRESH_INTERVAL_SEC:
            import agx_cli as ga

            return True, ga.load_cookie(), ga.load_state()
        _LAST_AUTO_REFRESH_TS = now

        import agx_cli as ga

        try:
            result = _harvest_with_fresh_browser(headless=True)
            ga.write_secret_file(ga.COOKIE_FILE, result["cookie_str"] + "\n")
            prev_au = str(state.get("authuser") or "").strip() or None
            new_state = ga.perform_sync(allow_unauth=False, quiet=True, authuser_override=prev_au)
            if new_state.get("logged_in"):
                with ga._state_flock():
                    disk = ga.load_state() or new_state
                    disk["cookie_source"] = {
                        "mode": "cdp",
                        "browser": result.get("browser") or "chromium",
                        "profile_id": "cdp-profile",
                        "refreshed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    ga.save_state(disk)
                    new_state["cookie_source"] = disk["cookie_source"]
                return True, result["cookie_str"], new_state
        except Exception:  # noqa: BLE001
            return False, "", state
    return False, "", state
