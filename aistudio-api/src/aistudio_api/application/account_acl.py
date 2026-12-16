"""账号 × 模型 访问控制（ACL）。

用途：让用户指定「哪个号能用哪些模型」。
比如某号额度紧张，就只给它分配便宜模型；某号专供 argon。

存储：``data/account_model_acl.json``

```json
{
  "acc_xxx": {"mode": "only", "models": ["gemini-3.5-flash-lite"]},
  "acc_yyy": {"mode": "all", "models": []}
}
```

- ``mode="all"``   —— 该号可用全部模型（默认，等于没配置）
- ``mode="only"``  —— 只能用 ``models`` 里列出的模型

选号时在 ``_get_eligible_candidates`` 里过滤；没有配置的账号视为 ``all``。
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from aistudio_api.config import resolve_data_dir
from aistudio_api.infrastructure.utils.common import atomic_write_json
from aistudio_api.infrastructure.utils.logger import get_logger

logger = get_logger("account_acl")

_lock = threading.Lock()
_cache: dict[str, dict[str, Any]] | None = None


def _storage_path() -> Path:
    return resolve_data_dir() / "account_model_acl.json"


def load() -> dict[str, dict[str, Any]]:
    global _cache
    with _lock:
        if _cache is not None:
            return {k: dict(v) for k, v in _cache.items()}
    path = _storage_path()
    data: dict[str, dict[str, Any]] = {}
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for aid, cfg in raw.items():
                    if not isinstance(cfg, dict):
                        continue
                    data[str(aid)] = {
                        "mode": str(cfg.get("mode") or "all"),
                        "models": [str(m) for m in (cfg.get("models") or [])],
                    }
        except Exception as exc:  # noqa: BLE001
            logger.warning("读取账号模型 ACL 失败，按全放开处理: %s", exc)
    with _lock:
        _cache = data
    return {k: dict(v) for k, v in data.items()}


def save(data: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    global _cache
    normalized: dict[str, dict[str, Any]] = {}
    for aid, cfg in (data or {}).items():
        if not isinstance(cfg, dict):
            continue
        mode = str(cfg.get("mode") or "all").lower()
        if mode not in {"all", "only"}:
            mode = "all"
        models = sorted({str(m).strip() for m in (cfg.get("models") or []) if str(m).strip()})
        # mode=all 或空列表都没必要存
        if mode == "all" or not models:
            continue
        normalized[str(aid)] = {"mode": mode, "models": models}

    path = _storage_path()
    try:
        atomic_write_json(path, normalized)
    except Exception as exc:  # noqa: BLE001
        logger.warning("保存账号模型 ACL 失败: %s", exc)
    with _lock:
        _cache = normalized
    logger.info("账号模型 ACL 已更新: %d 个号有额外限制", len(normalized))
    return {k: dict(v) for k, v in normalized.items()}


def is_allowed(account_id: str, base_model: str) -> bool:
    """该账号是否允许使用该模型（``base_model`` 是去掉前缀的真实名）。"""
    cfg = load().get(account_id)
    if not cfg or cfg.get("mode") != "only":
        return True
    name = (base_model or "").lower()
    return name in {m.lower() for m in cfg.get("models") or []}


def invalidate() -> None:
    global _cache
    with _lock:
        _cache = None
