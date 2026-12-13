#!/usr/bin/env python3
"""零依赖的 DevTools/CDP Cookie 续期模块（Windows App-Bound Encryption 场景）。

背景：Windows 上 Chromium v20+ 的 App-Bound Encryption 使第三方进程无法解密本地
Cookies 数据库（chrome_cookie.py 的浏览器扫描仅支持 macOS/Linux），Google 会话
轮换过期（1061）后只能手工重新导入。本模块改走浏览器官方 DevTools 协议 (CDP)：

1. 使用专用 --user-data-dir（`<BASE_DIR>/cdp-profile`）启动本机 Chromium 系浏览器
   （Brave / Chrome / Edge / Chromium）。Chromium M136+ 禁止在默认 Profile 上开启
   --remote-debugging-port，专用 Profile 是官方允许的自动化形态，且与用户日常
   浏览器完全隔离。
2. 无头访问 gemini.google.com：页面加载过程中的 Set-Cookie 会刷新
   __Secure-1PSIDTS，因此每次采集得到的都是新鲜令牌，会话可长期保活。
3. 经 Storage.getCookies 读取白名单键，写回 cookie.txt 并执行同步。

安全与隐私边界契约（与 chrome_cookie.py 相同）：
1. 仅读取/写回 `.google.com` 域的 Google 登录态白名单键，物理上绝不触碰任何其他
   网站 Cookie。
2. 零第三方依赖：自带最小 RFC6455 WebSocket 客户端（握手 + 客户端掩码帧 +
   分片重组 + ping/pong），HTTP 探测走 urllib 并显式禁用代理。
"""

from __future__ import annotations

import base64
import json
import secrets
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

AUTO_REFRESH_LOCK = threading.Lock()
_LAST_AUTO_REFRESH_TS = 0.0
_MIN_REFRESH_INTERVAL_SEC = 10.0

DEFAULT_CDP_PORT = 9222
DEFAULT_LOGIN_URL = "https://gemini.google.com/app"

# 本机 Chromium 系浏览器候选路径（按优先级探测，首个存在者生效）
_BROWSER_CANDIDATES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "win32",
        (
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Chromium\Application\chrome.exe",
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
            r"%LOCALAPPDATA%\Chromium\Application\chrome.exe",
        ),
    ),
    (
        "darwin",
        (
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ),
    ),
    (
        "linux",
        ("brave", "google-chrome", "google-chrome-stable", "microsoft-edge", "chromium", "chromium-browser"),
    ),
)


def _find_browser_exe() -> str:
    """按平台探测本机可用的 Chromium 系浏览器可执行文件（Linux 支持裸命令名）。"""
    for platform_key, candidates in _BROWSER_CANDIDATES:
        if sys.platform != platform_key:
            continue
        import os

        for cand in candidates:
            expanded = os.path.expandvars(cand)
            if platform_key == "linux" and "/" not in cand:
                found = None
                for d in os.environ.get("PATH", "").split(os.pathsep):
                    p = Path(d) / cand
                    if p.is_file():
                        found = str(p)
                        break
                if found:
                    return found
                continue
            if Path(expanded).is_file():
                return expanded
    raise RuntimeError("未找到本机 Brave/Chrome/Edge/Chromium 浏览器，无法进行 CDP 续期。")


def _default_profile_dir() -> Path:
    import agx_cli as ga

    return Path(ga.BASE_DIR) / "cdp-profile"


def cdp_profile_exists() -> bool:
    """专用 Profile 是否已被创建过（即用户至少完成过一次 `agx login --cdp-login`）。"""
    prof = _default_profile_dir()
    return prof.is_dir() and ((prof / "Local State").is_file() or (prof / "Default").is_dir())


def _probe_port(port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def _http_get_json(url: str, timeout: float = 3.0) -> dict[str, Any]:
    req = urllib.request.Request(url)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # 显式绕过系统代理
    with opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _wait_for_port(port: int, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _probe_port(port, timeout=0.8):
            return
        time.sleep(0.3)
    raise RuntimeError(f"CDP 端口 {port} 未就绪（是否有其他浏览器实例占用了该 Profile？）")


# ---------------------------------------------------------------------------
# 最小 RFC6455 WebSocket 客户端（仅满足 CDP 请求/响应所需）
# ---------------------------------------------------------------------------


class WsClient:
    def __init__(self, ws_url: str, timeout: float = 15.0) -> None:
        assert ws_url.startswith(("ws://", "wss://")), ws_url
        rest = ws_url[len("ws://"):] if ws_url.startswith("ws://") else ws_url[len("wss://"):]
        host_port, _, path = rest.partition("/")
        self._host, _, self._port_s = host_port.partition(":")
        self._path = "/" + path
        self._sock = socket.create_connection(
            (self._host, int(self._port_s or (443 if ws_url.startswith("wss://") else 80))), timeout=timeout
        )
        self._handshake()

    def _handshake(self) -> None:
        key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
        req = (
            f"GET {self._path} HTTP/1.1\r\n"
            f"Host: {self._host}:{self._port_s}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(req.encode("ascii"))
        buf = bytearray()
        while b"\r\n\r\n" not in buf:
            chunk = self._sock.recv(1)
            if not chunk:
                raise ConnectionError("WebSocket 握手中断")
            buf += chunk
        head = bytes(buf).decode("latin-1", errors="replace")
        if " 101 " not in head.splitlines()[0]:
            raise RuntimeError(f"WebSocket 握手被拒绝: {head.splitlines()[0][:120]}")

    @staticmethod
    def _read_exact(sock: socket.socket, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("WebSocket 连接关闭")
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
        """读取一条完整消息（自动处理分片重组 / ping→pong / close）。返回 None 表示对端关闭。"""
        frags: list[bytes] = []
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
                raise TimeoutError(f"CDP 调用超时: {method}")
            data = self.recv_message(deadline=deadline)
            if data is None:
                raise ConnectionError("CDP WebSocket 连接关闭")
            obj = json.loads(data)
            if obj.get("id") == msg_id:
                if "error" in obj:
                    raise RuntimeError(f"CDP 错误: {json.dumps(obj['error'], ensure_ascii=False)[:300]}")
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


def _filter_session_cookies(raw_cookies: list[dict[str, Any]]) -> tuple[dict[str, str], list[str]]:
    from chrome_cookie import CORE_REQUIRED_KEYS, GOOGLE_COOKIE_WHITELIST

    def is_google_domain(domain: str) -> bool:
        d = str(domain or "").lower().lstrip(".")
        return d == "google.com" or d.endswith(".google.com")

    def is_expired(item: dict[str, Any]) -> bool:
        # CDP expires 为秒级时间戳；0 / -1 表示会话 Cookie（保留）
        exp = float(item.get("expires") or 0)
        return exp > 0 and exp * 1000 <= time.time() * 1000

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
    port: int = DEFAULT_CDP_PORT,
    profile_dir: str | Path | None = None,
    headless: bool = True,
    login_url: str = DEFAULT_LOGIN_URL,
    launch_if_needed: bool = True,
    settle_seconds: float = 8.0,
) -> dict[str, Any]:
    """通过 CDP 读取专用 Profile 的 Google 白名单会话 Cookie。返回 {cookie_str, keys, browser}。"""
    prof = Path(profile_dir) if profile_dir else _default_profile_dir()
    prof.parent.mkdir(parents=True, exist_ok=True)

    version: dict[str, Any] | None = None
    proc: subprocess.Popen[Any] | None = None
    if _probe_port(port):
        pass  # 已有 agx 专用浏览器实例在运行，直接复用
    elif launch_if_needed:
        exe = _find_browser_exe()
        args = [
            exe,
            f"--user-data-dir={prof}",
            f"--remote-debugging-port={port}",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        if headless:
            args.append("--headless")
        # 访问 gemini.google.com（而非空白页）正是会话保活的关键：
        # 页面加载过程会触发 __Secure-1PSIDTS 的 Set-Cookie 轮换。
        args.append(login_url)
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _wait_for_port(port)
        version = _http_get_json(f"http://127.0.0.1:{port}/json/version")
    else:
        raise RuntimeError(f"CDP 端口 {port} 未就绪（专用 Profile 浏览器未运行）。")

    try:
        if version is None:
            version = _http_get_json(f"http://127.0.0.1:{port}/json/version")
        ws = WsClient(str(version.get("webSocketDebuggerUrl") or ""))
        try:
            if proc is not None and settle_seconds > 0:
                # 等待首屏加载完成，保证拿到的是刚轮换的新令牌
                time.sleep(settle_seconds)
            result = ws.call(1, "Storage.getCookies", {}, timeout=30.0)
        finally:
            ws.close()
        jar, missing = _filter_session_cookies(list(result.get("cookies") or []))
        if missing:
            raise RuntimeError(
                f"专用 Profile 中缺少核心 Google 会话键 ({', '.join(missing)})：请先执行 `agx login --cdp-login` 完成一次登录。"
            )
        cookie_str = "; ".join(f"{k}={v}" for k, v in jar.items())
        return {"cookie_str": cookie_str, "keys": jar, "browser": str(Path(version.get("Browser") or "chromium"))}
    finally:
        if proc is not None:
            time.sleep(0.2)
            proc.terminate()


def bootstrap_cdp_login(
    *,
    palette: Any = None,
    quiet: bool = False,
    auto_refresh: bool = True,
    show_browser: bool = False,
    port: int = DEFAULT_CDP_PORT,
) -> tuple[bool, str, dict[str, Any]]:
    """CDP 一键续期/首次登录入口（`agx login --cdp` / `--cdp-login`）。"""
    import agx_cli as ga

    pal = palette or ga.AnsiPalette("auto")

    def _say(msg: str) -> None:
        if not quiet:
            print(msg, flush=True)

    if show_browser:
        # 首次登录：可见窗口轮询等待用户完成 Google 登录（最长 5 分钟）
        _say(pal.meta("已打开专用 Profile 浏览器窗口，请在其中登录 Google 账号（完成后自动采集，最长等待 5 分钟）..."))
        prof = _default_profile_dir()
        exe = _find_browser_exe()
        proc = subprocess.Popen(
            [exe, f"--user-data-dir={prof}", f"--remote-debugging-port={port}", "--no-first-run",
             "--no-default-browser-check", DEFAULT_LOGIN_URL],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 300
        try:
            while time.monotonic() < deadline:
                if not _probe_port(port, timeout=0.8):
                    time.sleep(1.5)
                    continue
                try:
                    result = harvest_cookies_via_cdp(port=port, launch_if_needed=False, settle_seconds=0.0)
                except Exception:  # noqa: BLE001
                    time.sleep(3.0)
                    continue
                _say(pal.ok(f"检测到有效 Google 会话 ({len(result['keys'])} 个键)，正在写回并同步..."))
                return _write_and_sync(result, auto_refresh=auto_refresh, pal=pal, quiet=quiet)
            _say(pal.warn("等待登录超时（5 分钟）。"))
            return False, "", {}
        finally:
            time.sleep(0.5)
            try:
                proc.terminate()
            except Exception:  # noqa: BLE001
                pass

    _say(pal.meta("正在通过 DevTools/CDP 无头续期专用 Profile 的 Google 会话 (仅读写 .google.com 白名单键)..."))
    try:
        result = harvest_cookies_via_cdp(port=port, headless=True)
    except Exception as exc:  # noqa: BLE001
        _say(pal.warn(f"CDP 采集失败: {exc}"))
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
            print(pal.ok("已通过 CDP 续期 Google 会话：后续 Cookie 轮换过期将后台自动重连。"), flush=True)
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
            result = harvest_cookies_via_cdp(headless=True)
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
