"""网关调用日志：按 key 记录每次请求，供管理界面按密钥查看。

New API 自带的「通用日志」是按用户/令牌筛选的，且缓存回放、配额拒绝这些
发生在网关层的事件它根本看不到。所以这里单独记一份，口径与网关实际行为一致。

留存策略：以「每天 16:00 换日」为周期，保留最近 7 个周期（6 个完整历史周期
+ 当前周期），更早的自动裁掉；内存上限 20000 条，并防抖落盘到 logs.json，
网关重启不丢。
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

LOG_FILE = Path(
    os.getenv("GATEWAY_LOG_FILE", str(Path(__file__).resolve().parent / "cache" / "logs.json"))
)
MAX_ITEMS = 20000
SAVE_DELAY = 1.0

_LOCK = threading.Lock()
_LOGS: deque[dict[str, Any]] = deque(maxlen=MAX_ITEMS)
_LOADED = False
_SAVE_TIMER: threading.Timer | None = None


# ------------------------------------------------------------------ 周期与留存


def retention_cutoff_ts(
    now: float | None = None, *, cutoff_hour: int = 16, keep_cycles: int = 7
) -> float:
    """返回最早该保留的时间戳（本地时区）。

    16:00 换日：当前时间 < 16:00 时，本周期从昨天 16:00 开始，否则从今天 16:00。
    保留 keep_cycles 个周期（含当前），所以最早起点是
    `current_cycle_start - (keep_cycles - 1) 天`。
    """
    current = time.time() if now is None else float(now)
    local = datetime.fromtimestamp(current)
    start = local.replace(hour=cutoff_hour, minute=0, second=0, microsecond=0)
    if local.hour < cutoff_hour:
        start -= timedelta(days=1)
    keep = max(1, int(keep_cycles))
    return (start - timedelta(days=keep - 1)).timestamp()


def _prune_locked(now: float | None = None) -> int:
    """裁掉过期日志；返回删除条数。最旧一条仍有效时走 O(1) 快路径。"""
    if not _LOGS:
        return 0
    cutoff = retention_cutoff_ts(now)
    if float(_LOGS[-1].get("ts") or 0) >= cutoff:
        return 0
    kept = [item for item in _LOGS if float(item.get("ts") or 0) >= cutoff]
    removed = len(_LOGS) - len(kept)
    _LOGS.clear()
    _LOGS.extend(kept)
    return removed


# ------------------------------------------------------------------ 持久化


def _schedule_save() -> None:
    """防抖落盘：1 秒内多次写入只落一次。"""
    global _SAVE_TIMER
    if _SAVE_TIMER is not None:
        _SAVE_TIMER.cancel()
    timer = threading.Timer(SAVE_DELAY, save)
    timer.daemon = True
    _SAVE_TIMER = timer
    timer.start()


def save(*, force: bool = False) -> None:
    """原子写盘（tmp + os.replace），格式 {"logs": [...]}。"""
    global _SAVE_TIMER
    with _LOCK:
        if _SAVE_TIMER is not None:
            _SAVE_TIMER.cancel()
            _SAVE_TIMER = None
        payload = {"logs": [dict(item) for item in _LOGS]}
    try:
        path = LOG_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.write(fd, raw)
        finally:
            os.close(fd)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)
    except Exception:
        pass


def load() -> int:
    """从磁盘恢复；进程内只加载一次，返回最终条数。"""
    global _LOADED
    with _LOCK:
        if _LOADED:
            return len(_LOGS)
        _LOADED = True
    try:
        data = json.loads(LOG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return 0
    items = data.get("logs") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return 0
    cleaned = [
        it for it in items
        if isinstance(it, dict) and "ts" in it and "key_id" in it
    ]
    cleaned.sort(key=lambda it: float(it.get("ts") or 0))  # 旧 → 新
    with _LOCK:
        _LOGS.clear()
        for item in cleaned:
            _LOGS.appendleft(item)
        _prune_locked()
    return len(_LOGS)


def reset_for_test() -> None:
    """单测用：清空内存、取消定时器、重置加载标记（不动磁盘文件）。"""
    global _LOADED, _SAVE_TIMER
    with _LOCK:
        if _SAVE_TIMER is not None:
            _SAVE_TIMER.cancel()
            _SAVE_TIMER = None
        _LOGS.clear()
        _LOADED = False


# ------------------------------------------------------------------ 写入


def _as_int(value: Any) -> int | None:
    """usage 里的数值转 int；缺失/非数字一律当 None，不写 0 冒充。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value)


def record(
    *,
    key_id: str,
    key_name: str,
    model: str,
    status: int,
    duration_ms: float,
    is_cache: bool = False,
    is_stream: bool = False,
    error_type: str | None = None,
    error_message: str | None = None,
    quota_used: int | None = None,
    quota_limit: int | None = None,
    usage: dict[str, Any] | None = None,
) -> None:
    u = usage if isinstance(usage, dict) else {}
    with _LOCK:
        _LOGS.appendleft(
            {
                "ts": time.time(),
                "key_id": key_id,
                "key_name": key_name or "",
                "model": model or "",
                "status": int(status),
                "duration_ms": round(float(duration_ms), 1),
                "is_cache": bool(is_cache),
                "is_stream": bool(is_stream),
                "error_type": error_type or "",
                "error_message": (error_message or "")[:300],
                "quota_used": quota_used,
                "quota_limit": quota_limit,
                "prompt_tokens": _as_int(u.get("prompt_tokens")),
                "completion_tokens": _as_int(u.get("completion_tokens")),
                "total_tokens": _as_int(u.get("total_tokens")),
            }
        )
        _prune_locked()
    _schedule_save()


# ------------------------------------------------------------------ 查询


def _in_range(ts: float, start_ts: float | None, end_ts: float | None) -> bool:
    """周期筛选：start_ts <= ts < end_ts；不传的一端不限制。"""
    if start_ts is not None and ts < start_ts:
        return False
    if end_ts is not None and ts >= end_ts:
        return False
    return True


def _filter_items(
    key_id: str | None = None,
    model: str | None = None,
    only_error: bool = False,
    start_ts: float | None = None,
    end_ts: float | None = None,
) -> list[dict[str, Any]]:
    """统一过滤：时间区间 + 密钥 + 模型 + 只看失败。query / stats 共用。"""
    with _LOCK:
        _prune_locked()
        items = list(_LOGS)
    out: list[dict[str, Any]] = []
    for it in items:
        if not _in_range(it["ts"], start_ts, end_ts):
            continue
        if key_id and it["key_id"] != key_id:
            continue
        if model and it["model"] != model:
            continue
        if only_error and it["status"] < 400:
            continue
        out.append(it)
    return out


def query(
    key_id: str | None = None,
    model: str | None = None,
    only_error: bool = False,
    limit: int = 200,
    start_ts: float | None = None,
    end_ts: float | None = None,
) -> list[dict[str, Any]]:
    return _filter_items(key_id, model, only_error, start_ts, end_ts)[:limit]


def stats(
    key_id: str | None = None,
    model: str | None = None,
    only_error: bool = False,
    start_ts: float | None = None,
    end_ts: float | None = None,
) -> dict[str, Any]:
    """所有筛选条件一起生效，统计口径与列表完全一致。"""
    items = _filter_items(key_id, model, only_error, start_ts, end_ts)
    total = len(items)
    ok = sum(1 for i in items if i["status"] == 200)
    cache = sum(1 for i in items if i["is_cache"])
    return {
        "total": total,
        "ok": ok,
        "error": total - ok,
        "cache_hits": cache,
        # 只累加拿到的 usage，缺失的条目按 0 计
        "prompt_tokens": sum(i.get("prompt_tokens") or 0 for i in items),
        "completion_tokens": sum(i.get("completion_tokens") or 0 for i in items),
        "total_tokens": sum(i.get("total_tokens") or 0 for i in items),
    }


def models_of(
    key_id: str | None = None,
    start_ts: float | None = None,
    end_ts: float | None = None,
) -> list[str]:
    return sorted({
        i["model"]
        for i in _filter_items(key_id, None, False, start_ts, end_ts)
        if i["model"]
    })


def clear() -> int:
    with _LOCK:
        n = len(_LOGS)
        _LOGS.clear()
    _schedule_save()
    return n
