"""Standalone API key store replacing New API's token & wallet tables."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

_LOCK = threading.Lock()
_TOKENS: list[dict[str, Any]] = []
_NEXT_ID = 1
_LOADED = False


def storage_path() -> Path:
    raw = (os.getenv("GATEWAY_TOKENS_FILE") or "").strip()
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parent / "cache" / "tokens.json"


def key_id(api_key: str) -> str:
    raw = (api_key or "").strip()
    if not raw:
        return ""
    if not raw.startswith("sk-"):
        raw = "sk-" + raw
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _persist() -> None:
    p = storage_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    payload = {"next_id": _NEXT_ID, "items": _TOKENS}
    data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, p)


def _migrate_from_newapi_db() -> int:
    db = (os.getenv("GATEWAY_NEWAPI_DB") or "").strip()
    if not db or not Path(db).is_file():
        return 0
    imported = 0
    try:
        c = sqlite3.connect(db, timeout=5.0)
        try:
            rows = c.execute(
                "SELECT id, name, key, status, deleted_at FROM tokens ORDER BY id ASC"
            ).fetchall()
        finally:
            c.close()
        global _NEXT_ID
        seen_keys: set[str] = set()
        for tid, name, raw_key, status, deleted_at in rows:
            if deleted_at is not None or not raw_key:
                continue
            k = str(raw_key).strip()
            if k.startswith("sk-"):
                k = k[3:]
            if not k or k in seen_keys:
                continue
            seen_keys.add(k)
            num_id = int(tid) if isinstance(tid, int) and tid > 0 else _NEXT_ID
            _NEXT_ID = max(_NEXT_ID, num_id + 1)
            _TOKENS.append(
                {
                    "id": num_id,
                    "name": str(name or f"key-{num_id}"),
                    "key": k,
                    "status": 1 if status in (None, 1) else 2,
                    "allow_web_search": True,
                    "created_at": int(time.time()),
                }
            )
            imported += 1
    except Exception:
        return 0
    return imported


def load(force: bool = False) -> int:
    global _TOKENS, _NEXT_ID, _LOADED
    with _LOCK:
        if _LOADED and not force:
            return len(_TOKENS)
        _TOKENS = []
        _NEXT_ID = 1
        p = storage_path()
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                items = data.get("items") if isinstance(data, dict) else []
                if isinstance(items, list):
                    for it in items:
                        if isinstance(it, dict) and it.get("key"):
                            _TOKENS.append(dict(it))
                if isinstance(data, dict) and isinstance(data.get("next_id"), int):
                    _NEXT_ID = max(_NEXT_ID, data["next_id"])
                for it in _TOKENS:
                    if isinstance(it.get("id"), int):
                        _NEXT_ID = max(_NEXT_ID, it["id"] + 1)
            except Exception:
                _TOKENS = []
        else:
            migrated = _migrate_from_newapi_db()
            if migrated:
                _persist()
        _LOADED = True
        return len(_TOKENS)


def list_all() -> list[dict[str, Any]]:
    load()
    with _LOCK:
        return [dict(it) for it in reversed(_TOKENS)]


def create(name: str) -> dict[str, Any]:
    load()
    global _NEXT_ID
    clean_name = (name or "").strip() or "friend"
    with _LOCK:
        tid = _NEXT_ID
        _NEXT_ID += 1
        item = {
            "id": tid,
            "name": clean_name,
            "key": secrets.token_hex(24),
            "status": 1,
            "allow_web_search": True,
            "created_at": int(time.time()),
        }
        _TOKENS.append(item)
        _persist()
        return dict(item)


def seed_for_test(api_key: str, name: str = "test-key", status: int = 1) -> dict[str, Any]:
    load()
    global _NEXT_ID
    raw = (api_key or "").strip()
    if raw.startswith("sk-"):
        raw = raw[3:]
    with _LOCK:
        for it in _TOKENS:
            if it.get("key") == raw:
                it["name"] = name
                it["status"] = status
                _persist()
                return dict(it)
        tid = _NEXT_ID
        _NEXT_ID += 1
        item = {
            "id": tid,
            "name": name,
            "key": raw,
            "status": status,
            "created_at": int(time.time()),
        }
        _TOKENS.append(item)
        _persist()
        return dict(item)


def toggle(token_id: int) -> dict[str, Any] | None:
    load()
    with _LOCK:
        for it in _TOKENS:
            if it.get("id") == token_id:
                it["status"] = 2 if it.get("status") == 1 else 1
                _persist()
                return dict(it)
    return None


def toggle_web_search(token_id: int) -> dict[str, Any] | None:
    load()
    with _LOCK:
        for it in _TOKENS:
            if it.get("id") == token_id:
                it["allow_web_search"] = not bool(it.get("allow_web_search", True))
                _persist()
                return dict(it)
    return None


def delete(token_id: int) -> bool:
    load()
    with _LOCK:
        for i, it in enumerate(_TOKENS):
            if it.get("id") == token_id:
                _TOKENS.pop(i)
                _persist()
                return True
    return False


def clear() -> None:
    load()
    global _NEXT_ID
    with _LOCK:
        _TOKENS.clear()
        _NEXT_ID = 1
        _persist()


def verify(api_key: str) -> dict[str, Any] | None:
    load()
    raw = (api_key or "").strip()
    if not raw:
        return None
    if raw.startswith("sk-"):
        raw = raw[3:]
    with _LOCK:
        for it in _TOKENS:
            if it.get("key") == raw and it.get("status") == 1:
                return dict(it)
    return None


def index_active() -> dict[str, dict[str, str]]:
    load()
    out: dict[str, dict[str, str]] = {}
    with _LOCK:
        for it in _TOKENS:
            if it.get("status") != 1:
                continue
            k = str(it.get("key") or "")
            if not k:
                continue
            full = "sk-" + k
            kid = key_id(full)
            out[kid] = {"name": str(it.get("name") or ""), "key": full}
    return out


def display_index() -> dict[str, dict[str, Any]]:
    load()
    out: dict[str, dict[str, Any]] = {}
    with _LOCK:
        for it in _TOKENS:
            k = str(it.get("key") or "")
            if not k:
                continue
            kid = key_id("sk-" + k)
            out[kid] = {"name": str(it.get("name") or ""), "deleted": False}
    return out
