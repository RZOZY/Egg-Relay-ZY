"""给 HTTP/2 上游连接加应用层心跳（PING 帧）。

## 为什么需要

Google 前端对空闲连接有约 **125 秒**超时（实测：`gstatic` 125.0s、
`akalimakersuite-pa.clients6.google.com` 126.0s，换 US/JP 节点都一样，所以是
服务器端行为，不是代理）。

而工具包裹（transport_tool）模式下，正文塞在 `functionCall.args` 里必须整体交付，
上游生成期间**一个字节都不发**（实测 11/11 条 `ttft == dur`）。上下文大时这段等待
要 90~135 秒，正好踩在 125 秒超时上 → `RemoteProtocolError: Server disconnected`。

## 为什么 PING 能救

HTTP/2 的 PING 帧是**连接层**控制帧，不属于任何请求流，不影响正在进行的请求，
但会产生 TCP 字节，让对端认为连接活跃。

实测（同一 HTTP/2 连接，请求发出后空闲）：

    不发 PING  →  126.0s 被关
    每 30s PING →  撑满 200s 未断（6 个 PING 全部收到 ACK）
    每 60s PING →  撑满 200s 未断

## 怎么接进来

httpx 不暴露手动发 PING 的接口，所以这里 patch `httpcore` 的
`AsyncHTTP2Connection`：每次发起请求前确保连接上有心跳任务，连接关闭时取消。

写 PING 时复用 httpcore 自己的 `_write_lock`，避免和请求体写入交错。

环境变量：
    AISTUDIO_H2_HEARTBEAT=1        是否启用心跳（0 关闭）
    AISTUDIO_H2_HEARTBEAT_INTERVAL 心跳间隔秒数（默认 30）
"""

from __future__ import annotations

import asyncio
import os

from aistudio_api.infrastructure.utils.logger import get_logger

logger = get_logger("h2_heartbeat")

_TASK_ATTR = "_aistudio_heartbeat_task"
_installed = False
_interval = 30.0
_ping_count = 0
_heartbeats_started = 0
_last_ping_at: float | None = None
_last_error: str | None = None
_selftest_result: dict[str, object] = {"ok": False, "checked": False, "message": "尚未自检"}

# httpcore 里我们要碰的内部字段。改名就意味着补丁失效。
_REQUIRED_ATTRS = ("_h2_state", "_network_stream", "_write_lock")


def _selftest() -> dict[str, object]:
    """安装前静态自检：确认 httpcore / h2 的内部结构没改名。

    用 ``__code__.co_names`` 读字节码里的属性名，比读源码可靠
    （源码可能拿不到，且不受注释影响）。
    """
    try:
        from httpcore._async.http2 import AsyncHTTP2Connection
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "checked": True, "missing": [], "message": f"无法导入 httpcore: {exc}"}

    init = getattr(AsyncHTTP2Connection, "__init__", None)
    code = getattr(init, "__code__", None)
    if code is None:
        return {"ok": False, "checked": True, "missing": [], "message": "拿不到 __init__ 字节码"}

    names = set(code.co_names)
    missing = [n for n in _REQUIRED_ATTRS if n not in names]
    if missing:
        return {
            "ok": False,
            "checked": True,
            "missing": missing,
            "message": f"httpcore 内部字段改名，缺少: {', '.join(missing)}",
        }

    try:
        from h2.connection import H2Connection

        if not hasattr(H2Connection, "ping"):
            return {
                "ok": False,
                "checked": True,
                "missing": ["H2Connection.ping"],
                "message": "h2 库缺少 ping 方法",
            }
        if not hasattr(H2Connection, "data_to_send"):
            return {
                "ok": False,
                "checked": True,
                "missing": ["H2Connection.data_to_send"],
                "message": "h2 库缺少 data_to_send 方法",
            }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "checked": True, "missing": [], "message": f"无法导入 h2: {exc}"}

    return {
        "ok": True,
        "checked": True,
        "missing": [],
        "message": f"httpcore {_httpcore_version()} / h2 结构校验通过",
    }


def _httpcore_version() -> str:
    try:
        import httpcore

        return getattr(httpcore, "__version__", "?")
    except Exception:  # noqa: BLE001
        return "?"


def enabled() -> bool:
    raw = os.getenv("AISTUDIO_H2_HEARTBEAT")
    if raw is None or not raw.strip():
        return True
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def interval() -> float:
    raw = os.getenv("AISTUDIO_H2_HEARTBEAT_INTERVAL")
    if raw is None or not raw.strip():
        return 30.0
    try:
        return max(5.0, float(raw.strip()))
    except ValueError:
        return 30.0


async def _heartbeat(conn, every: float) -> None:
    """定期往连接写一个 PING 帧，直到连接关闭或任务被取消。"""
    global _ping_count, _last_ping_at, _last_error
    try:
        while True:
            await asyncio.sleep(every)
            state = getattr(conn, "_h2_state", None)
            stream = getattr(conn, "_network_stream", None)
            lock = getattr(conn, "_write_lock", None)
            if state is None or stream is None or lock is None:
                _last_error = "连接缺少 _h2_state/_network_stream/_write_lock"
                return
            if getattr(state, "closed", False):
                return
            try:
                async with lock:
                    state.ping(b"aistudio")
                    out = state.data_to_send()
                    if out:
                        await stream.write(out)
                        _ping_count += 1
                        _last_ping_at = asyncio.get_event_loop().time()
            except Exception as exc:  # noqa: BLE001
                # 连接已断或 h2 状态异常，静默退出（请求侧会自己报错）
                _last_error = f"{type(exc).__name__}: {exc}"
                return
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001
        _last_error = f"{type(exc).__name__}: {exc}"
        return


def _ensure_heartbeat(conn) -> None:
    global _heartbeats_started
    task = getattr(conn, _TASK_ATTR, None)
    if task is not None and not task.done():
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    task = loop.create_task(_heartbeat(conn, _interval))
    setattr(conn, _TASK_ATTR, task)
    _heartbeats_started += 1


def _stop_heartbeat(conn) -> None:
    task = getattr(conn, _TASK_ATTR, None)
    if task is not None and not task.done():
        task.cancel()
    setattr(conn, _TASK_ATTR, None)


def install() -> bool:
    """安装心跳补丁。重复调用无副作用。返回是否安装成功。

    安装前会做一次**静态自检**：确认 httpcore / h2 的内部结构没改名。
    自检失败就不 patch（保持原样，请求照常走，只是会回到会被断连的状态），
    避免装出一半导致的诡异行为。
    """
    global _installed, _interval, _selftest_result
    if _installed:
        return True
    if not enabled():
        _selftest_result = {"ok": False, "checked": True, "message": "已通过环境变量禁用"}
        logger.info("HTTP/2 心跳已禁用（AISTUDIO_H2_HEARTBEAT=0）")
        return False

    # ---- 启动自检 ----
    _selftest_result = _selftest()
    if not _selftest_result.get("ok"):
        logger.error(
            "HTTP/2 心跳自检失败，不安装补丁: %s（请求不受影响，但长等待仍会被上游断连）",
            _selftest_result.get("message"),
        )
        return False
    logger.info("HTTP/2 心跳自检通过: %s", _selftest_result.get("message"))

    try:
        from httpcore._async.http2 import AsyncHTTP2Connection
    except Exception as exc:  # noqa: BLE001
        logger.warning("无法导入 httpcore HTTP/2 连接类，心跳未启用: %s", exc)
        return False

    _interval = interval()
    orig_handle = AsyncHTTP2Connection.handle_async_request
    orig_aclose = AsyncHTTP2Connection.aclose

    async def handle_async_request(self, request):
        try:
            _ensure_heartbeat(self)
        except Exception:  # noqa: BLE001
            pass
        return await orig_handle(self, request)

    async def aclose(self):
        try:
            _stop_heartbeat(self)
        except Exception:  # noqa: BLE001
            pass
        return await orig_aclose(self)

    AsyncHTTP2Connection.handle_async_request = handle_async_request
    AsyncHTTP2Connection.aclose = aclose
    _installed = True
    logger.info(
        "HTTP/2 心跳已启用: 每 %.0f 秒一个 PING 帧（应对上游 ~125 秒空闲超时）",
        _interval,
    )
    return True


def stats() -> dict[str, object]:
    return {
        "installed": _installed,
        "enabled": enabled(),
        "interval": _interval,
        "pings_sent": _ping_count,
        "heartbeats_started": _heartbeats_started,
        "last_error": _last_error,
        "selftest": _selftest_result,
    }
