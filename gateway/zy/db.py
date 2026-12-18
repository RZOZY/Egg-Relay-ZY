"""Unified SQLite persistence & quota/key/Discord/log engine for Egg-Relay-ZY.

All persistent state lives under `<EGG_DATA_DIR>/gateway/egg_relay.db` (default `./data/gateway/egg_relay.db`)
so backup and VPS migration (Altare -> GitHub Student Pack DigitalOcean/Azure) is a single archive.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .buckets import DEFAULT_MODEL_BUCKETS, is_model_allowed, resolve_bucket
from .rate_limit import SlidingWindowRateLimiter
from .time_utils import next_pt_midnight_ts, pt_date_key, seconds_until_pt_midnight

UNLIMITED = -1
_REPO_ROOT = Path(__file__).resolve().parents[2]


def get_data_dir() -> Path:
    raw = (os.getenv("EGG_DATA_DIR") or "").strip()
    if raw:
        return Path(raw)
    return _REPO_ROOT / "data"


def default_db_path() -> Path:
    raw = (os.getenv("GATEWAY_DB_PATH") or "").strip()
    if raw:
        return Path(raw)
    return get_data_dir() / "gateway" / "egg_relay.db"


def compute_key_id(api_key: str) -> str:
    raw = (api_key or "").strip()
    if not raw:
        return ""
    if not raw.startswith("sk-"):
        raw = "sk-" + raw
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def normalize_api_key(api_key: str) -> str:
    raw = (api_key or "").strip()
    if not raw:
        return ""
    return raw if raw.startswith("sk-") else f"sk-{raw}"


def mask_api_key(api_key: str) -> str:
    full = normalize_api_key(api_key)
    if len(full) <= 12:
        return "sk-****"
    return f"{full[:7]}****{full[-4:]}"


def _json_loads(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def _json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


@dataclass
class QuotaReservation:
    subject_id: str
    pt_date: str
    bucket_id: str
    key_row_id: int
    key_id: str
    key_name: str
    discord_id: str | None
    save_payload: bool
    allow_web_search: bool
    allowed_account_tiers: list[str]
    model: str
    used_before: int
    limit: int
    committed: bool = False
    released: bool = False


@dataclass
class AccessDecision:
    allowed: bool
    status_code: int = 200
    error_type: str = ""
    message: str = ""
    retry_after: int = 0
    bucket_id: str = "other"
    used: int = 0
    limit: int = UNLIMITED
    key_row: dict[str, Any] | None = None
    policy: dict[str, Any] = field(default_factory=dict)
    reservation: QuotaReservation | None = None


class ZyStore:
    """Thread-safe SQLite store with concurrency-safe quota reservations."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else default_db_path()
        self._lock = threading.RLock()
        self._inflight: dict[tuple[str, str, str], int] = {}
        self._inflight_total: dict[tuple[str, str], int] = {}
        self._inflight_lifetime: dict[int, int] = {}
        self.rpm_limiter = SlidingWindowRateLimiter(window_seconds=60.0)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=5000")
        return conn

    def _init_db(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS quota_tiers (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        daily_total_limit INTEGER NOT NULL DEFAULT -1,
                        bucket_limits_json TEXT NOT NULL DEFAULT '{}',
                        fallback_bucket_limit INTEGER NOT NULL DEFAULT 25,
                        rpm_limit INTEGER NOT NULL DEFAULT 10,
                        allowed_models_json TEXT NOT NULL DEFAULT '[]',
                        allowed_account_tiers_json TEXT NOT NULL DEFAULT '[]',
                        discord_role_id TEXT DEFAULT NULL,
                        priority INTEGER NOT NULL DEFAULT 100,
                        updated_at REAL NOT NULL DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS model_buckets (
                        id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        match_patterns_json TEXT NOT NULL DEFAULT '[]',
                        default_daily_limit INTEGER NOT NULL DEFAULT 25,
                        enabled INTEGER NOT NULL DEFAULT 1,
                        sort_order INTEGER NOT NULL DEFAULT 100,
                        updated_at REAL NOT NULL DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS discord_users (
                        discord_id TEXT PRIMARY KEY,
                        username TEXT NOT NULL DEFAULT '',
                        global_name TEXT NOT NULL DEFAULT '',
                        avatar TEXT NOT NULL DEFAULT '',
                        guild_id TEXT NOT NULL DEFAULT '',
                        guild_verified_at REAL NOT NULL DEFAULT 0,
                        tier_id TEXT NOT NULL DEFAULT 'default',
                        roles_json TEXT NOT NULL DEFAULT '[]',
                        custom_total_limit INTEGER DEFAULT NULL,
                        custom_bucket_limits_json TEXT DEFAULT NULL,
                        custom_rpm_limit INTEGER DEFAULT NULL,
                        is_banned INTEGER NOT NULL DEFAULT 0,
                        ban_reason TEXT NOT NULL DEFAULT '',
                        note TEXT NOT NULL DEFAULT '',
                        created_at REAL NOT NULL DEFAULT 0,
                        updated_at REAL NOT NULL DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS api_keys (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        key_value TEXT NOT NULL UNIQUE,
                        key_id TEXT NOT NULL UNIQUE,
                        owner_type TEXT NOT NULL DEFAULT 'manual',
                        discord_id TEXT DEFAULT NULL,
                        name TEXT NOT NULL DEFAULT 'friend',
                        enabled INTEGER NOT NULL DEFAULT 1,
                        allow_web_search INTEGER NOT NULL DEFAULT 1,
                        expires_at REAL DEFAULT NULL,
                        total_limit INTEGER NOT NULL DEFAULT -1,
                        total_used INTEGER NOT NULL DEFAULT 0,
                        daily_total_override INTEGER DEFAULT NULL,
                        bucket_limits_override_json TEXT DEFAULT NULL,
                        rpm_override INTEGER DEFAULT NULL,
                        allowed_models_json TEXT NOT NULL DEFAULT '[]',
                        allowed_account_tiers_json TEXT NOT NULL DEFAULT '[]',
                        save_payload INTEGER NOT NULL DEFAULT 0,
                        created_at REAL NOT NULL DEFAULT 0,
                        updated_at REAL NOT NULL DEFAULT 0
                    );
                    CREATE INDEX IF NOT EXISTS idx_api_keys_discord ON api_keys(discord_id);

                    CREATE TABLE IF NOT EXISTS daily_usage (
                        subject_id TEXT NOT NULL,
                        pt_date TEXT NOT NULL,
                        bucket_id TEXT NOT NULL,
                        success_count INTEGER NOT NULL DEFAULT 0,
                        error_count INTEGER NOT NULL DEFAULT 0,
                        updated_at REAL NOT NULL DEFAULT 0,
                        PRIMARY KEY (subject_id, pt_date, bucket_id)
                    );

                    CREATE TABLE IF NOT EXISTS request_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ts REAL NOT NULL,
                        pt_date TEXT NOT NULL,
                        key_id TEXT NOT NULL DEFAULT '',
                        key_name TEXT NOT NULL DEFAULT '',
                        discord_id TEXT DEFAULT NULL,
                        protocol TEXT NOT NULL DEFAULT 'openai',
                        model TEXT NOT NULL DEFAULT '',
                        bucket_id TEXT NOT NULL DEFAULT 'other',
                        upstream_account TEXT NOT NULL DEFAULT '',
                        status_code INTEGER NOT NULL DEFAULT 200,
                        duration_ms REAL NOT NULL DEFAULT 0,
                        is_stream INTEGER NOT NULL DEFAULT 0,
                        is_cache INTEGER NOT NULL DEFAULT 0,
                        prompt_tokens INTEGER NOT NULL DEFAULT 0,
                        completion_tokens INTEGER NOT NULL DEFAULT 0,
                        total_tokens INTEGER NOT NULL DEFAULT 0,
                        error_type TEXT NOT NULL DEFAULT '',
                        error_message TEXT NOT NULL DEFAULT '',
                        request_payload TEXT DEFAULT NULL,
                        response_payload TEXT DEFAULT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_request_logs_ts ON request_logs(ts DESC);
                    CREATE INDEX IF NOT EXISTS idx_request_logs_key ON request_logs(key_id, ts DESC);

                    CREATE TABLE IF NOT EXISTS system_settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL DEFAULT '',
                        updated_at REAL NOT NULL DEFAULT 0
                    );
                    """
                )
                now = time.time()
                # Clean up retired/hallucinated legacy default buckets (Argon/4A, Pro, Flash, Veo)
                for retired_id in ("Argon", "Pro", "Flash", "Veo"):
                    conn.execute("DELETE FROM model_buckets WHERE id = ?", (retired_id,))
                # Seed default model buckets aligned with live Google AI Studio catalog
                for b in DEFAULT_MODEL_BUCKETS:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO model_buckets
                        (id, display_name, match_patterns_json, default_daily_limit, enabled, sort_order, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            b["id"],
                            b["display_name"],
                            _json_dumps(b["match_patterns"]),
                            int(b["default_daily_limit"]),
                            1 if b.get("enabled", True) else 0,
                            int(b.get("sort_order", 100)),
                            now,
                        ),
                    )
                # Seed default Discord charity tier
                default_bucket_map = {
                    b["id"]: int(b["default_daily_limit"]) for b in DEFAULT_MODEL_BUCKETS
                }
                conn.execute(
                    """
                    INSERT OR IGNORE INTO quota_tiers
                    (id, name, description, daily_total_limit, bucket_limits_json, fallback_bucket_limit,
                     rpm_limit, allowed_models_json, allowed_account_tiers_json, discord_role_id, priority, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "default",
                        "公益默认档",
                        "社区服务器成员默认每日配额（太平洋时间 00:00 自动刷新）",
                        UNLIMITED,
                        _json_dumps(default_bucket_map),
                        25,
                        10,
                        "[]",
                        "[]",
                        None,
                        100,
                        now,
                    ),
                )
                # Sync any newly added default buckets into existing default tier without overwriting admin edits
                trow = conn.execute(
                    "SELECT bucket_limits_json FROM quota_tiers WHERE id = 'default'"
                ).fetchone()
                if trow is not None:
                    cur_bmap = _json_loads(trow["bucket_limits_json"], {})
                    changed_bmap = False
                    for bk, bv in default_bucket_map.items():
                        if bk not in cur_bmap:
                            cur_bmap[bk] = bv
                            changed_bmap = True
                    if changed_bmap:
                        conn.execute(
                            "UPDATE quota_tiers SET bucket_limits_json=?, updated_at=? WHERE id='default'",
                            (_json_dumps(cur_bmap), now),
                        )
                default_settings = {
                    "site_title": "雲妈小锅饭",
                    "site_announcement": "欢迎来到雲妈小锅饭！请通过 Discord 验证目标服务器成员身份领取专属 Key，每日太平洋时间 00:00 自动刷新。",
                    "discord_client_id": os.getenv("DISCORD_CLIENT_ID", ""),
                    "discord_client_secret": os.getenv("DISCORD_CLIENT_SECRET", ""),
                    "discord_redirect_uri": os.getenv("DISCORD_REDIRECT_URI", ""),
                    "discord_allowed_guild_ids": os.getenv("DISCORD_ALLOWED_GUILD_IDS", ""),
                    "discord_guild_name": os.getenv("DISCORD_GUILD_NAME", "类脑服务器"),
                    "discord_guild_invite_url": os.getenv("DISCORD_GUILD_INVITE_URL", ""),
                    "discord_auth_mode": "oauth_guild",  # future: 'bot_role'
                    "discord_bot_token": "",  # reserved for future Role tiering
                    "global_save_payload": "0",  # privacy-first default OFF
                    "mihomo_subscription_url": "",
                    "mihomo_proxy_enabled": "1",
                    "mihomo_selected_node": "",
                    "mihomo_auto_url_test": "0",
                    "public_base_url": os.getenv("PUBLIC_BASE_URL", ""),
                    "tunnel_mode": "quick",  # quick | named
                    "tunnel_token": "",
                }
                for k, v in default_settings.items():
                    conn.execute(
                        "INSERT OR IGNORE INTO system_settings (key, value, updated_at) VALUES (?, ?, ?)",
                        (k, str(v), now),
                    )
                conn.execute(
                    "UPDATE system_settings SET value = ?, updated_at = ? WHERE key = 'site_title' AND value IN ('Egg-Relay-ZY 公益发鸡蛋站', 'Egg-Relay-ZY 公益站', 'Egg-Relay-ZY')",
                    ("雲妈小锅饭", now),
                )
                conn.execute(
                    "UPDATE system_settings SET value = ?, updated_at = ? WHERE key = 'site_announcement' AND value LIKE '欢迎来到公益站！%'",
                    (default_settings["site_announcement"], now),
                )
                conn.commit()
            finally:
                conn.close()

    # ------------------------------------------------------------------ Settings

    def get_setting(self, key: str, default: str = "") -> str:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT value FROM system_settings WHERE key = ?", (key,)
                ).fetchone()
                return str(row["value"]) if row is not None else default
            finally:
                conn.close()

    def get_all_settings(self, *, mask_secrets: bool = False) -> dict[str, str]:
        secret_keys = {
            "discord_client_secret",
            "discord_bot_token",
            "mihomo_subscription_url",
            "tunnel_token",
        }
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT key, value FROM system_settings").fetchall()
                out: dict[str, str] = {}
                for r in rows:
                    k = str(r["key"])
                    v = str(r["value"])
                    if mask_secrets and k in secret_keys and v:
                        out[k] = "***" + v[-4:] if len(v) > 6 else "******"
                    else:
                        out[k] = v
                return out
            finally:
                conn.close()

    def set_settings(self, updates: dict[str, Any]) -> dict[str, str]:
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                for k, v in updates.items():
                    if v is None:
                        continue
                    val = str(v)
                    conn.execute(
                        """
                        INSERT INTO system_settings (key, value, updated_at)
                        VALUES (?, ?, ?)
                        ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
                        """,
                        (str(k), val, now),
                    )
                conn.commit()
            finally:
                conn.close()
        return self.get_all_settings()

    # ------------------------------------------------------------------ Model Buckets

    def list_buckets(self) -> list[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM model_buckets ORDER BY sort_order ASC, id ASC"
                ).fetchall()
                return [
                    {
                        "id": r["id"],
                        "display_name": r["display_name"],
                        "match_patterns": _json_loads(r["match_patterns_json"], []),
                        "default_daily_limit": int(r["default_daily_limit"]),
                        "enabled": bool(r["enabled"]),
                        "sort_order": int(r["sort_order"]),
                        "updated_at": float(r["updated_at"]),
                    }
                    for r in rows
                ]
            finally:
                conn.close()

    def upsert_bucket(
        self,
        bucket_id: str,
        *,
        display_name: str | None = None,
        match_patterns: list[str] | None = None,
        default_daily_limit: int | None = None,
        enabled: bool | None = None,
        sort_order: int | None = None,
    ) -> dict[str, Any]:
        bid = str(bucket_id).strip()
        if not bid:
            raise ValueError("bucket_id cannot be empty")
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                existing = conn.execute(
                    "SELECT * FROM model_buckets WHERE id = ?", (bid,)
                ).fetchone()
                d_name = (
                    display_name
                    if display_name is not None
                    else (existing["display_name"] if existing else bid)
                )
                patterns = (
                    [str(p).strip() for p in match_patterns if str(p).strip()]
                    if match_patterns is not None
                    else (_json_loads(existing["match_patterns_json"], []) if existing else [bid.lower()])
                )
                limit_val = (
                    int(default_daily_limit)
                    if default_daily_limit is not None
                    else (int(existing["default_daily_limit"]) if existing else 25)
                )
                en_val = (
                    (1 if enabled else 0)
                    if enabled is not None
                    else (int(existing["enabled"]) if existing else 1)
                )
                order_val = (
                    int(sort_order)
                    if sort_order is not None
                    else (int(existing["sort_order"]) if existing else 100)
                )
                conn.execute(
                    """
                    INSERT INTO model_buckets
                    (id, display_name, match_patterns_json, default_daily_limit, enabled, sort_order, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        display_name=excluded.display_name,
                        match_patterns_json=excluded.match_patterns_json,
                        default_daily_limit=excluded.default_daily_limit,
                        enabled=excluded.enabled,
                        sort_order=excluded.sort_order,
                        updated_at=excluded.updated_at
                    """,
                    (bid, d_name, _json_dumps(patterns), limit_val, en_val, order_val, now),
                )
                # Keep default tier synced when its bucket limit wasn't explicitly removed
                trow = conn.execute(
                    "SELECT bucket_limits_json FROM quota_tiers WHERE id = 'default'"
                ).fetchone()
                if trow is not None and default_daily_limit is not None:
                    bmap = _json_loads(trow["bucket_limits_json"], {})
                    bmap[bid] = limit_val
                    conn.execute(
                        "UPDATE quota_tiers SET bucket_limits_json=?, updated_at=? WHERE id='default'",
                        (_json_dumps(bmap), now),
                    )
                conn.commit()
            finally:
                conn.close()
        return next(b for b in self.list_buckets() if b["id"] == bid)

    def delete_bucket(self, bucket_id: str) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM model_buckets WHERE id = ?", (bucket_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    # ------------------------------------------------------------------ Quota Tiers

    def _row_to_tier(self, r: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": r["id"],
            "name": r["name"],
            "description": r["description"],
            "daily_total_limit": int(r["daily_total_limit"]),
            "bucket_limits": _json_loads(r["bucket_limits_json"], {}),
            "fallback_bucket_limit": int(r["fallback_bucket_limit"]),
            "rpm_limit": int(r["rpm_limit"]),
            "allowed_models": _json_loads(r["allowed_models_json"], []),
            "allowed_account_tiers": _json_loads(r["allowed_account_tiers_json"], []),
            "discord_role_id": r["discord_role_id"],
            "priority": int(r["priority"]),
            "updated_at": float(r["updated_at"]),
        }

    def list_tiers(self) -> list[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT * FROM quota_tiers ORDER BY priority ASC, id ASC"
                ).fetchall()
                return [self._row_to_tier(r) for r in rows]
            finally:
                conn.close()

    def get_tier(self, tier_id: str) -> dict[str, Any]:
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute(
                    "SELECT * FROM quota_tiers WHERE id = ?", (tier_id,)
                ).fetchone()
                if r is None:
                    r = conn.execute(
                        "SELECT * FROM quota_tiers WHERE id = 'default'"
                    ).fetchone()
                assert r is not None
                return self._row_to_tier(r)
            finally:
                conn.close()

    def upsert_tier(self, tier_id: str, data: dict[str, Any]) -> dict[str, Any]:
        tid = str(tier_id).strip()
        if not tid:
            raise ValueError("tier_id required")
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                existing = conn.execute(
                    "SELECT * FROM quota_tiers WHERE id = ?", (tid,)
                ).fetchone()
                cur = self._row_to_tier(existing) if existing else {
                    "name": tid,
                    "description": "",
                    "daily_total_limit": UNLIMITED,
                    "bucket_limits": {"4C": 25, "4N": 25, "4H": 25},
                    "fallback_bucket_limit": 25,
                    "rpm_limit": 10,
                    "allowed_models": [],
                    "allowed_account_tiers": [],
                    "discord_role_id": None,
                    "priority": 100,
                }
                for field_name in (
                    "name",
                    "description",
                    "daily_total_limit",
                    "bucket_limits",
                    "fallback_bucket_limit",
                    "rpm_limit",
                    "allowed_models",
                    "allowed_account_tiers",
                    "discord_role_id",
                    "priority",
                ):
                    if field_name in data and data[field_name] is not None:
                        cur[field_name] = data[field_name]
                conn.execute(
                    """
                    INSERT INTO quota_tiers
                    (id, name, description, daily_total_limit, bucket_limits_json, fallback_bucket_limit,
                     rpm_limit, allowed_models_json, allowed_account_tiers_json, discord_role_id, priority, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        name=excluded.name,
                        description=excluded.description,
                        daily_total_limit=excluded.daily_total_limit,
                        bucket_limits_json=excluded.bucket_limits_json,
                        fallback_bucket_limit=excluded.fallback_bucket_limit,
                        rpm_limit=excluded.rpm_limit,
                        allowed_models_json=excluded.allowed_models_json,
                        allowed_account_tiers_json=excluded.allowed_account_tiers_json,
                        discord_role_id=excluded.discord_role_id,
                        priority=excluded.priority,
                        updated_at=excluded.updated_at
                    """,
                    (
                        tid,
                        str(cur["name"]),
                        str(cur["description"]),
                        int(cur["daily_total_limit"]),
                        _json_dumps(cur["bucket_limits"]),
                        int(cur["fallback_bucket_limit"]),
                        int(cur["rpm_limit"]),
                        _json_dumps(cur["allowed_models"]),
                        _json_dumps(cur["allowed_account_tiers"]),
                        cur["discord_role_id"] or None,
                        int(cur["priority"]),
                        now,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        return self.get_tier(tid)

    # ------------------------------------------------------------------ Discord Users & Keys

    def _row_to_discord_user(self, r: sqlite3.Row) -> dict[str, Any]:
        return {
            "discord_id": r["discord_id"],
            "username": r["username"],
            "global_name": r["global_name"],
            "avatar": r["avatar"],
            "guild_id": r["guild_id"],
            "guild_verified_at": float(r["guild_verified_at"]),
            "tier_id": r["tier_id"],
            "roles": _json_loads(r["roles_json"], []),
            "custom_total_limit": r["custom_total_limit"],
            "custom_bucket_limits": _json_loads(r["custom_bucket_limits_json"], None)
            if r["custom_bucket_limits_json"] is not None
            else None,
            "custom_rpm_limit": r["custom_rpm_limit"],
            "is_banned": bool(r["is_banned"]),
            "ban_reason": r["ban_reason"],
            "note": r["note"],
            "created_at": float(r["created_at"]),
            "updated_at": float(r["updated_at"]),
        }

    def _row_to_key(self, r: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": int(r["id"]),
            "key_value": r["key_value"],
            "key_preview": mask_api_key(r["key_value"]),
            "key_id": r["key_id"],
            "owner_type": r["owner_type"],
            "discord_id": r["discord_id"],
            "name": r["name"],
            "enabled": bool(r["enabled"]),
            "allow_web_search": bool(r["allow_web_search"]),
            "expires_at": float(r["expires_at"]) if r["expires_at"] is not None else None,
            "total_limit": int(r["total_limit"]),
            "total_used": int(r["total_used"]),
            "daily_total_override": r["daily_total_override"],
            "bucket_limits_override": _json_loads(r["bucket_limits_override_json"], None)
            if r["bucket_limits_override_json"] is not None
            else None,
            "rpm_override": r["rpm_override"],
            "allowed_models": _json_loads(r["allowed_models_json"], []),
            "allowed_account_tiers": _json_loads(r["allowed_account_tiers_json"], []),
            "save_payload": bool(r["save_payload"]),
            "created_at": float(r["created_at"]),
            "updated_at": float(r["updated_at"]),
        }

    def _generate_key_value(self, prefix: str = "sk-egg-") -> str:
        return f"{prefix}{secrets.token_hex(20)}"

    def issue_or_get_discord_key(
        self,
        *,
        discord_id: str,
        username: str,
        global_name: str = "",
        avatar: str = "",
        guild_id: str = "",
        roles: list[str] | None = None,
        resolved_tier_id: str | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Upsert a Discord community member and ensure they have 1 bound personal API key."""
        did = str(discord_id).strip()
        if not did:
            raise ValueError("discord_id required")
        now = time.time()
        display = (global_name or username or did).strip()
        with self._lock:
            conn = self._connect()
            try:
                existing_user = conn.execute(
                    "SELECT * FROM discord_users WHERE discord_id = ?", (did,)
                ).fetchone()
                if existing_user is None:
                    tier_id = resolved_tier_id or "default"
                    conn.execute(
                        """
                        INSERT INTO discord_users
                        (discord_id, username, global_name, avatar, guild_id, guild_verified_at,
                         tier_id, roles_json, is_banned, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                        """,
                        (
                            did,
                            username,
                            global_name or username,
                            avatar,
                            guild_id,
                            now,
                            tier_id,
                            _json_dumps(roles or []),
                            now,
                            now,
                        ),
                    )
                else:
                    tier_id = resolved_tier_id or existing_user["tier_id"] or "default"
                    roles_json = (
                        _json_dumps(roles)
                        if roles is not None
                        else existing_user["roles_json"]
                    )
                    conn.execute(
                        """
                        UPDATE discord_users
                        SET username=?, global_name=?, avatar=?, guild_id=?, guild_verified_at=?,
                            tier_id=?, roles_json=?, updated_at=?
                        WHERE discord_id=?
                        """,
                        (
                            username,
                            global_name or username,
                            avatar,
                            guild_id or existing_user["guild_id"],
                            now,
                            tier_id,
                            roles_json,
                            now,
                            did,
                        ),
                    )

                key_row = conn.execute(
                    "SELECT * FROM api_keys WHERE owner_type='discord' AND discord_id=? ORDER BY id ASC LIMIT 1",
                    (did,),
                ).fetchone()
                if key_row is None:
                    kv = self._generate_key_value("sk-egg-")
                    kid = compute_key_id(kv)
                    conn.execute(
                        """
                        INSERT INTO api_keys
                        (key_value, key_id, owner_type, discord_id, name, enabled, allow_web_search,
                         save_payload, created_at, updated_at)
                        VALUES (?, ?, 'discord', ?, ?, 1, 1, 0, ?, ?)
                        """,
                        (kv, kid, did, f"DC:{display}", now, now),
                    )
                    key_row = conn.execute(
                        "SELECT * FROM api_keys WHERE key_id = ?", (kid,)
                    ).fetchone()
                user_row = conn.execute(
                    "SELECT * FROM discord_users WHERE discord_id = ?", (did,)
                ).fetchone()
                conn.commit()
                assert user_row is not None and key_row is not None
                return self._row_to_discord_user(user_row), self._row_to_key(key_row)
            finally:
                conn.close()

    def rotate_discord_key(self, discord_id: str) -> dict[str, Any] | None:
        """Replace a Discord user's API key value while keeping today's daily_usage intact."""
        did = str(discord_id).strip()
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                key_row = conn.execute(
                    "SELECT * FROM api_keys WHERE owner_type='discord' AND discord_id=? ORDER BY id ASC LIMIT 1",
                    (did,),
                ).fetchone()
                if key_row is None:
                    return None
                new_val = self._generate_key_value("sk-egg-")
                new_kid = compute_key_id(new_val)
                conn.execute(
                    "UPDATE api_keys SET key_value=?, key_id=?, updated_at=? WHERE id=?",
                    (new_val, new_kid, now, key_row["id"]),
                )
                updated = conn.execute(
                    "SELECT * FROM api_keys WHERE id = ?", (key_row["id"],)
                ).fetchone()
                conn.commit()
                return self._row_to_key(updated) if updated else None
            finally:
                conn.close()

    def get_discord_user(self, discord_id: str) -> dict[str, Any] | None:
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute(
                    "SELECT * FROM discord_users WHERE discord_id = ?", (discord_id,)
                ).fetchone()
                return self._row_to_discord_user(r) if r else None
            finally:
                conn.close()

    def list_discord_users(self) -> list[dict[str, Any]]:
        pt_today = pt_date_key()
        with self._lock:
            conn = self._connect()
            try:
                users = conn.execute(
                    "SELECT * FROM discord_users ORDER BY updated_at DESC"
                ).fetchall()
                out: list[dict[str, Any]] = []
                for u in users:
                    ud = self._row_to_discord_user(u)
                    krow = conn.execute(
                        "SELECT * FROM api_keys WHERE owner_type='discord' AND discord_id=? LIMIT 1",
                        (u["discord_id"],),
                    ).fetchone()
                    ud["key"] = self._row_to_key(krow) if krow else None
                    usage_rows = conn.execute(
                        "SELECT bucket_id, success_count, error_count FROM daily_usage WHERE subject_id=? AND pt_date=?",
                        (f"discord:{u['discord_id']}", pt_today),
                    ).fetchall()
                    ud["today_usage"] = {
                        str(ur["bucket_id"]): int(ur["success_count"])
                        for ur in usage_rows
                    }
                    out.append(ud)
                return out
            finally:
                conn.close()

    def update_discord_user(self, discord_id: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute(
                    "SELECT * FROM discord_users WHERE discord_id = ?", (discord_id,)
                ).fetchone()
                if r is None:
                    return None
                u = self._row_to_discord_user(r)
                if "tier_id" in patch and patch["tier_id"]:
                    u["tier_id"] = str(patch["tier_id"])
                if "custom_total_limit" in patch:
                    val = patch["custom_total_limit"]
                    u["custom_total_limit"] = int(val) if val not in (None, "") else None
                if "custom_bucket_limits" in patch:
                    val = patch["custom_bucket_limits"]
                    u["custom_bucket_limits"] = dict(val) if isinstance(val, dict) else None
                if "custom_rpm_limit" in patch:
                    val = patch["custom_rpm_limit"]
                    u["custom_rpm_limit"] = int(val) if val not in (None, "") else None
                if "is_banned" in patch:
                    u["is_banned"] = bool(patch["is_banned"])
                if "ban_reason" in patch:
                    u["ban_reason"] = str(patch["ban_reason"] or "")
                if "note" in patch:
                    u["note"] = str(patch["note"] or "")

                conn.execute(
                    """
                    UPDATE discord_users
                    SET tier_id=?, custom_total_limit=?, custom_bucket_limits_json=?,
                        custom_rpm_limit=?, is_banned=?, ban_reason=?, note=?, updated_at=?
                    WHERE discord_id=?
                    """,
                    (
                        u["tier_id"],
                        u["custom_total_limit"],
                        _json_dumps(u["custom_bucket_limits"])
                        if u["custom_bucket_limits"] is not None
                        else None,
                        u["custom_rpm_limit"],
                        1 if u["is_banned"] else 0,
                        u["ban_reason"],
                        u["note"],
                        now,
                        discord_id,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        return self.get_discord_user(discord_id)

    def create_manual_key(
        self,
        *,
        name: str = "friend",
        key_value: str | None = None,
        prefix: str = "sk-zy-",
        expires_at: float | None = None,
        total_limit: int = UNLIMITED,
        daily_total_override: int | None = None,
        bucket_limits_override: dict[str, int] | None = None,
        rpm_override: int | None = None,
        allowed_models: list[str] | None = None,
        allowed_account_tiers: list[str] | None = None,
        allow_web_search: bool = True,
        save_payload: bool = False,
    ) -> dict[str, Any]:
        now = time.time()
        kv = normalize_api_key(key_value) if key_value else self._generate_key_value(prefix)
        kid = compute_key_id(kv)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    """
                    INSERT INTO api_keys
                    (key_value, key_id, owner_type, discord_id, name, enabled, allow_web_search,
                     expires_at, total_limit, total_used, daily_total_override, bucket_limits_override_json,
                     rpm_override, allowed_models_json, allowed_account_tiers_json, save_payload,
                     created_at, updated_at)
                    VALUES (?, ?, 'manual', NULL, ?, 1, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        kv,
                        kid,
                        (name or "friend").strip(),
                        1 if allow_web_search else 0,
                        float(expires_at) if expires_at is not None else None,
                        int(total_limit),
                        int(daily_total_override) if daily_total_override is not None else None,
                        _json_dumps(bucket_limits_override)
                        if bucket_limits_override is not None
                        else None,
                        int(rpm_override) if rpm_override is not None else None,
                        _json_dumps(allowed_models or []),
                        _json_dumps(allowed_account_tiers or []),
                        1 if save_payload else 0,
                        now,
                        now,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM api_keys WHERE key_id = ?", (kid,)
                ).fetchone()
                conn.commit()
                assert row is not None
                return self._row_to_key(row)
            finally:
                conn.close()

    def list_keys(self) -> list[dict[str, Any]]:
        pt_today = pt_date_key()
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("SELECT * FROM api_keys ORDER BY id DESC").fetchall()
                out: list[dict[str, Any]] = []
                for r in rows:
                    kd = self._row_to_key(r)
                    subj = self._subject_id_for_key(kd)
                    urows = conn.execute(
                        "SELECT bucket_id, success_count FROM daily_usage WHERE subject_id=? AND pt_date=?",
                        (subj, pt_today),
                    ).fetchall()
                    kd["today_usage"] = {
                        str(ur["bucket_id"]): int(ur["success_count"]) for ur in urows
                    }
                    kd["status_label"] = self._compute_key_status_label(kd)
                    out.append(kd)
                return out
            finally:
                conn.close()

    def _compute_key_status_label(self, kd: dict[str, Any], *, now: float | None = None) -> str:
        ts = time.time() if now is None else float(now)
        if not kd.get("enabled", True):
            return "disabled"
        if kd.get("expires_at") is not None and ts >= float(kd["expires_at"]):
            return "expired"
        tlim = int(kd.get("total_limit", UNLIMITED))
        if tlim != UNLIMITED and int(kd.get("total_used", 0)) >= tlim:
            return "exhausted"
        return "active"

    def get_key_by_id(self, row_id: int) -> dict[str, Any] | None:
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute("SELECT * FROM api_keys WHERE id = ?", (row_id,)).fetchone()
                return self._row_to_key(r) if r else None
            finally:
                conn.close()

    def get_key_by_value(self, api_key: str) -> dict[str, Any] | None:
        full = normalize_api_key(api_key)
        if not full:
            return None
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute(
                    "SELECT * FROM api_keys WHERE key_value = ?", (full,)
                ).fetchone()
                return self._row_to_key(r) if r else None
            finally:
                conn.close()

    def update_key(self, row_id: int, patch: dict[str, Any]) -> dict[str, Any] | None:
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute("SELECT * FROM api_keys WHERE id = ?", (row_id,)).fetchone()
                if r is None:
                    return None
                k = self._row_to_key(r)
                if "name" in patch and patch["name"] is not None:
                    k["name"] = str(patch["name"]).strip() or k["name"]
                if "enabled" in patch:
                    k["enabled"] = bool(patch["enabled"])
                if "allow_web_search" in patch:
                    k["allow_web_search"] = bool(patch["allow_web_search"])
                if "save_payload" in patch:
                    k["save_payload"] = bool(patch["save_payload"])
                if "expires_at" in patch:
                    v = patch["expires_at"]
                    k["expires_at"] = float(v) if v not in (None, "") else None
                if "total_limit" in patch:
                    v = patch["total_limit"]
                    k["total_limit"] = int(v) if v not in (None, "") else UNLIMITED
                if "daily_total_override" in patch:
                    v = patch["daily_total_override"]
                    k["daily_total_override"] = int(v) if v not in (None, "") else None
                if "bucket_limits_override" in patch:
                    v = patch["bucket_limits_override"]
                    k["bucket_limits_override"] = dict(v) if isinstance(v, dict) else None
                if "rpm_override" in patch:
                    v = patch["rpm_override"]
                    k["rpm_override"] = int(v) if v not in (None, "") else None
                if "allowed_models" in patch and isinstance(patch["allowed_models"], list):
                    k["allowed_models"] = [str(x).strip() for x in patch["allowed_models"] if str(x).strip()]
                if "allowed_account_tiers" in patch and isinstance(patch["allowed_account_tiers"], list):
                    k["allowed_account_tiers"] = [str(x).strip() for x in patch["allowed_account_tiers"] if str(x).strip()]
                if patch.get("reset_total_used"):
                    k["total_used"] = 0

                conn.execute(
                    """
                    UPDATE api_keys
                    SET name=?, enabled=?, allow_web_search=?, expires_at=?, total_limit=?, total_used=?,
                        daily_total_override=?, bucket_limits_override_json=?, rpm_override=?,
                        allowed_models_json=?, allowed_account_tiers_json=?, save_payload=?, updated_at=?
                    WHERE id=?
                    """,
                    (
                        k["name"],
                        1 if k["enabled"] else 0,
                        1 if k["allow_web_search"] else 0,
                        k["expires_at"],
                        int(k["total_limit"]),
                        int(k["total_used"]),
                        k["daily_total_override"],
                        _json_dumps(k["bucket_limits_override"])
                        if k["bucket_limits_override"] is not None
                        else None,
                        k["rpm_override"],
                        _json_dumps(k["allowed_models"]),
                        _json_dumps(k["allowed_account_tiers"]),
                        1 if k["save_payload"] else 0,
                        now,
                        row_id,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
        return self.get_key_by_id(row_id)

    def regenerate_key_value(self, row_id: int) -> dict[str, Any] | None:
        now = time.time()
        with self._lock:
            conn = self._connect()
            try:
                r = conn.execute("SELECT * FROM api_keys WHERE id = ?", (row_id,)).fetchone()
                if r is None:
                    return None
                prefix = "sk-egg-" if r["owner_type"] == "discord" else "sk-zy-"
                new_val = self._generate_key_value(prefix)
                new_kid = compute_key_id(new_val)
                conn.execute(
                    "UPDATE api_keys SET key_value=?, key_id=?, updated_at=? WHERE id=?",
                    (new_val, new_kid, now, row_id),
                )
                conn.commit()
            finally:
                conn.close()
        return self.get_key_by_id(row_id)

    def delete_key(self, row_id: int) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM api_keys WHERE id = ?", (row_id,))
                conn.commit()
                return cur.rowcount > 0
            finally:
                conn.close()

    def reset_daily_usage(self, subject_id: str, bucket_id: str | None = None, *, pt_date: str | None = None) -> int:
        day = pt_date or pt_date_key()
        with self._lock:
            conn = self._connect()
            try:
                if bucket_id:
                    cur = conn.execute(
                        "DELETE FROM daily_usage WHERE subject_id=? AND pt_date=? AND bucket_id=?",
                        (subject_id, day, bucket_id),
                    )
                else:
                    cur = conn.execute(
                        "DELETE FROM daily_usage WHERE subject_id=? AND pt_date=?",
                        (subject_id, day),
                    )
                conn.commit()
                return cur.rowcount
            finally:
                conn.close()

    # ------------------------------------------------------------------ Policy & Concurrency-Safe Quota Engine

    def _subject_id_for_key(self, key_row: dict[str, Any]) -> str:
        if key_row.get("owner_type") == "discord" and key_row.get("discord_id"):
            return f"discord:{key_row['discord_id']}"
        return f"key:{key_row['id']}"

    def resolve_effective_policy(self, key_row: dict[str, Any]) -> dict[str, Any]:
        """Resolve effective policy: Tier defaults -> Discord user overrides -> Key overrides."""
        buckets = self.list_buckets()
        default_bucket_map = {b["id"]: int(b["default_daily_limit"]) for b in buckets if b.get("enabled", True)}

        discord_user: dict[str, Any] | None = None
        if key_row.get("discord_id"):
            discord_user = self.get_discord_user(str(key_row["discord_id"]))
        tier_id = (discord_user or {}).get("tier_id") or "default"
        tier = self.get_tier(tier_id)

        bucket_limits: dict[str, int] = dict(default_bucket_map)
        for bid, val in (tier.get("bucket_limits") or {}).items():
            bucket_limits[str(bid)] = int(val)
        daily_total_limit = int(tier.get("daily_total_limit", UNLIMITED))
        fallback_bucket_limit = int(tier.get("fallback_bucket_limit", 25))
        rpm_limit = int(tier.get("rpm_limit", 10))
        allowed_models = list(tier.get("allowed_models") or [])
        allowed_account_tiers = list(tier.get("allowed_account_tiers") or [])

        if discord_user is not None:
            if discord_user.get("custom_total_limit") is not None:
                daily_total_limit = int(discord_user["custom_total_limit"])
            if isinstance(discord_user.get("custom_bucket_limits"), dict):
                for bid, val in discord_user["custom_bucket_limits"].items():
                    bucket_limits[str(bid)] = int(val)
            if discord_user.get("custom_rpm_limit") is not None:
                rpm_limit = int(discord_user["custom_rpm_limit"])

        if key_row.get("daily_total_override") is not None:
            daily_total_limit = int(key_row["daily_total_override"])
        if isinstance(key_row.get("bucket_limits_override"), dict):
            for bid, val in key_row["bucket_limits_override"].items():
                bucket_limits[str(bid)] = int(val)
        if key_row.get("rpm_override") is not None:
            rpm_limit = int(key_row["rpm_override"])
        if key_row.get("allowed_models"):
            allowed_models = list(key_row["allowed_models"])
        if key_row.get("allowed_account_tiers"):
            allowed_account_tiers = list(key_row["allowed_account_tiers"])

        global_save = self.get_setting("global_save_payload", "0") == "1"
        save_payload = bool(global_save and key_row.get("save_payload", False))

        return {
            "subject_id": self._subject_id_for_key(key_row),
            "tier_id": tier_id,
            "tier_name": tier.get("name", tier_id),
            "is_banned": bool((discord_user or {}).get("is_banned", False)),
            "ban_reason": (discord_user or {}).get("ban_reason", ""),
            "daily_total_limit": daily_total_limit,
            "bucket_limits": bucket_limits,
            "fallback_bucket_limit": fallback_bucket_limit,
            "rpm_limit": rpm_limit,
            "allowed_models": allowed_models,
            "allowed_account_tiers": allowed_account_tiers,
            "save_payload": save_payload,
            "buckets": buckets,
        }

    def acquire_quota_slot(
        self,
        api_key: str,
        model: str,
        *,
        now: float | None = None,
        check_rpm: bool = True,
    ) -> AccessDecision:
        """Validate Key, permissions, RPM, and atomically reserve 1 quota slot in-flight.

        Call commit_quota_slot(reservation) ONLY when upstream returns HTTP 200.
        Call release_quota_slot(reservation) on any error or client cancel (0 deduction).
        """
        ts = time.time() if now is None else float(now)
        key_row = self.get_key_by_value(api_key)
        if key_row is None:
            return AccessDecision(
                allowed=False,
                status_code=401,
                error_type="authentication_error",
                message="无效的 API 密钥，请先前往公益门户通过 Discord 登录领取。",
            )
        if not key_row.get("enabled", True):
            return AccessDecision(
                allowed=False,
                status_code=403,
                error_type="key_disabled",
                message="该 API 密钥已被管理员停用。",
                key_row=key_row,
            )
        if key_row.get("expires_at") is not None and ts >= float(key_row["expires_at"]):
            return AccessDecision(
                allowed=False,
                status_code=403,
                error_type="key_expired",
                message="该 API 密钥已过期。",
                key_row=key_row,
            )

        policy = self.resolve_effective_policy(key_row)
        if policy["is_banned"]:
            reason = f"（{policy['ban_reason']}）" if policy["ban_reason"] else ""
            return AccessDecision(
                allowed=False,
                status_code=403,
                error_type="account_banned",
                message=f"你的社区账号已被限制使用公益站{reason}。",
                key_row=key_row,
                policy=policy,
            )

        buckets = policy["buckets"]
        if not is_model_allowed(model, policy["allowed_models"], buckets):
            return AccessDecision(
                allowed=False,
                status_code=403,
                error_type="model_not_allowed",
                message=f"当前密钥无权调用模型「{model}」。",
                key_row=key_row,
                policy=policy,
            )

        bucket_id = resolve_bucket(model, buckets)
        subject_id = policy["subject_id"]

        if check_rpm:
            rpm_ok, _rem, retry_after = self.rpm_limiter.check_and_hit(
                subject_id, policy["rpm_limit"], now=ts
            )
            if not rpm_ok:
                return AccessDecision(
                    allowed=False,
                    status_code=429,
                    error_type="rpm_limit_exceeded",
                    message=f"请求过于频繁（上限 {policy['rpm_limit']} 次/分钟），请 {retry_after} 秒后重试。",
                    retry_after=retry_after,
                    bucket_id=bucket_id,
                    key_row=key_row,
                    policy=policy,
                )

        pt_day = pt_date_key(ts)
        with self._lock:
            conn = self._connect()
            try:
                # 1. Lifetime total limit (typically for manual keys)
                total_limit = int(key_row.get("total_limit", UNLIMITED))
                if total_limit != UNLIMITED:
                    fresh_row = conn.execute(
                        "SELECT total_used FROM api_keys WHERE id = ?", (key_row["id"],)
                    ).fetchone()
                    lifetime_used = int(fresh_row["total_used"]) if fresh_row else int(key_row["total_used"])
                    in_flight_life = self._inflight_lifetime.get(key_row["id"], 0)
                    if lifetime_used + in_flight_life >= total_limit:
                        return AccessDecision(
                            allowed=False,
                            status_code=429,
                            error_type="total_quota_exceeded",
                            message=f"该密钥总调用次数已用完（{lifetime_used} / {total_limit}）。",
                            bucket_id=bucket_id,
                            used=lifetime_used,
                            limit=total_limit,
                            key_row=key_row,
                            policy=policy,
                        )

                # 2. Daily total limit (PT day)
                daily_total_limit = int(policy["daily_total_limit"])
                if daily_total_limit != UNLIMITED:
                    trow = conn.execute(
                        "SELECT success_count FROM daily_usage WHERE subject_id=? AND pt_date=? AND bucket_id='__total__'",
                        (subject_id, pt_day),
                    ).fetchone()
                    used_total = int(trow["success_count"]) if trow else 0
                    inflight_total = self._inflight_total.get((subject_id, pt_day), 0)
                    if used_total + inflight_total >= daily_total_limit:
                        sec_left = seconds_until_pt_midnight(ts)
                        return AccessDecision(
                            allowed=False,
                            status_code=429,
                            error_type="daily_total_quota_exceeded",
                            message=f"今日总调用次数已用完（{used_total} / {daily_total_limit}），将于太平洋时间 00:00 自动刷新。",
                            retry_after=sec_left,
                            bucket_id=bucket_id,
                            used=used_total,
                            limit=daily_total_limit,
                            key_row=key_row,
                            policy=policy,
                        )

                # 3. Per-model-bucket daily limit (PT day, e.g., 4C=25, 4N=25, 4H=25)
                bucket_limits = policy["bucket_limits"]
                bucket_limit = int(
                    bucket_limits.get(bucket_id, policy["fallback_bucket_limit"])
                )
                brow = conn.execute(
                    "SELECT success_count FROM daily_usage WHERE subject_id=? AND pt_date=? AND bucket_id=?",
                    (subject_id, pt_day, bucket_id),
                ).fetchone()
                used_bucket = int(brow["success_count"]) if brow else 0
                inflight_bucket = self._inflight.get((subject_id, pt_day, bucket_id), 0)
                if bucket_limit != UNLIMITED and (used_bucket + inflight_bucket >= bucket_limit):
                    sec_left = seconds_until_pt_midnight(ts)
                    return AccessDecision(
                        allowed=False,
                        status_code=429,
                        error_type="bucket_quota_exceeded",
                        message=f"模型档位「{bucket_id}」今日配额已用完（{used_bucket} / {bucket_limit}），将于太平洋时间 00:00 自动刷新。",
                        retry_after=sec_left,
                        bucket_id=bucket_id,
                        used=used_bucket,
                        limit=bucket_limit,
                        key_row=key_row,
                        policy=policy,
                    )

                # Reserve in-flight counters atomically
                self._inflight[(subject_id, pt_day, bucket_id)] = inflight_bucket + 1
                self._inflight_total[(subject_id, pt_day)] = (
                    self._inflight_total.get((subject_id, pt_day), 0) + 1
                )
                self._inflight_lifetime[key_row["id"]] = (
                    self._inflight_lifetime.get(key_row["id"], 0) + 1
                )
            finally:
                conn.close()

        reservation = QuotaReservation(
            subject_id=subject_id,
            pt_date=pt_day,
            bucket_id=bucket_id,
            key_row_id=key_row["id"],
            key_id=key_row["key_id"],
            key_name=key_row["name"],
            discord_id=key_row.get("discord_id"),
            save_payload=policy["save_payload"],
            allow_web_search=bool(key_row.get("allow_web_search", True)),
            allowed_account_tiers=list(policy["allowed_account_tiers"]),
            model=model,
            used_before=used_bucket,
            limit=bucket_limit,
        )
        return AccessDecision(
            allowed=True,
            status_code=200,
            bucket_id=bucket_id,
            used=used_bucket,
            limit=bucket_limit,
            key_row=key_row,
            policy=policy,
            reservation=reservation,
        )

    def _decrement_inflight_locked(self, res: QuotaReservation) -> None:
        k1 = (res.subject_id, res.pt_date, res.bucket_id)
        v1 = self._inflight.get(k1, 0) - 1
        if v1 > 0:
            self._inflight[k1] = v1
        else:
            self._inflight.pop(k1, None)

        k2 = (res.subject_id, res.pt_date)
        v2 = self._inflight_total.get(k2, 0) - 1
        if v2 > 0:
            self._inflight_total[k2] = v2
        else:
            self._inflight_total.pop(k2, None)

        v3 = self._inflight_lifetime.get(res.key_row_id, 0) - 1
        if v3 > 0:
            self._inflight_lifetime[res.key_row_id] = v3
        else:
            self._inflight_lifetime.pop(res.key_row_id, None)

    def commit_quota_slot(self, res: QuotaReservation | None) -> None:
        """Commit 1 successful call to SQLite and release the in-flight reservation."""
        if res is None:
            return
        now = time.time()
        with self._lock:
            if res.committed or res.released:
                return
            res.committed = True
            self._decrement_inflight_locked(res)
            conn = self._connect()
            try:
                for bid in (res.bucket_id, "__total__"):
                    conn.execute(
                        """
                        INSERT INTO daily_usage (subject_id, pt_date, bucket_id, success_count, error_count, updated_at)
                        VALUES (?, ?, ?, 1, 0, ?)
                        ON CONFLICT(subject_id, pt_date, bucket_id)
                        DO UPDATE SET success_count = success_count + 1, updated_at = excluded.updated_at
                        """,
                        (res.subject_id, res.pt_date, bid, now),
                    )
                conn.execute(
                    "UPDATE api_keys SET total_used = total_used + 1, updated_at = ? WHERE id = ?",
                    (now, res.key_row_id),
                )
                conn.commit()
            finally:
                conn.close()

    def release_quota_slot(self, res: QuotaReservation | None, *, record_error: bool = False) -> None:
        """Release an in-flight reservation without deducting quota (used on failure/cancel)."""
        if res is None:
            return
        now = time.time()
        with self._lock:
            if res.committed or res.released:
                return
            res.released = True
            self._decrement_inflight_locked(res)
            if record_error:
                conn = self._connect()
                try:
                    conn.execute(
                        """
                        INSERT INTO daily_usage (subject_id, pt_date, bucket_id, success_count, error_count, updated_at)
                        VALUES (?, ?, ?, 0, 1, ?)
                        ON CONFLICT(subject_id, pt_date, bucket_id)
                        DO UPDATE SET error_count = error_count + 1, updated_at = excluded.updated_at
                        """,
                        (res.subject_id, res.pt_date, res.bucket_id, now),
                    )
                    conn.commit()
                finally:
                    conn.close()

    # ------------------------------------------------------------------ Quota Snapshot (for Portal /my & Admin)

    def get_quota_snapshot_for_key(self, key_row: dict[str, Any], *, now: float | None = None) -> dict[str, Any]:
        ts = time.time() if now is None else float(now)
        pt_day = pt_date_key(ts)
        policy = self.resolve_effective_policy(key_row)
        subject_id = policy["subject_id"]
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    "SELECT bucket_id, success_count, error_count FROM daily_usage WHERE subject_id=? AND pt_date=?",
                    (subject_id, pt_day),
                ).fetchall()
                used_map = {str(r["bucket_id"]): int(r["success_count"]) for r in rows}
            finally:
                conn.close()

        bucket_items = []
        for b in policy["buckets"]:
            if not b.get("enabled", True):
                continue
            bid = b["id"]
            lim = int(policy["bucket_limits"].get(bid, policy["fallback_bucket_limit"]))
            used = used_map.get(bid, 0)
            bucket_items.append(
                {
                    "id": bid,
                    "display_name": b["display_name"],
                    "limit": lim,
                    "used": used,
                    "remaining": UNLIMITED if lim == UNLIMITED else max(0, lim - used),
                }
            )
        total_used_today = used_map.get("__total__", sum(x["used"] for x in bucket_items))
        total_limit_today = int(policy["daily_total_limit"])
        return {
            "pt_date": pt_day,
            "next_reset_ts": next_pt_midnight_ts(ts),
            "seconds_until_reset": seconds_until_pt_midnight(ts),
            "tier_id": policy["tier_id"],
            "tier_name": policy["tier_name"],
            "rpm_limit": policy["rpm_limit"],
            "daily_total_limit": total_limit_today,
            "daily_total_used": total_used_today,
            "daily_total_remaining": (
                UNLIMITED
                if total_limit_today == UNLIMITED
                else max(0, total_limit_today - total_used_today)
            ),
            "buckets": bucket_items,
            "lifetime_total_limit": int(key_row.get("total_limit", UNLIMITED)),
            "lifetime_total_used": int(key_row.get("total_used", 0)),
            "expires_at": key_row.get("expires_at"),
            "status": self._compute_key_status_label(key_row, now=ts),
            "save_payload": policy["save_payload"],
        }

    # ------------------------------------------------------------------ Privacy-Isolated Request Logs

    def record_log(
        self,
        *,
        key_id: str,
        key_name: str,
        model: str,
        status_code: int,
        duration_ms: float,
        discord_id: str | None = None,
        protocol: str = "openai",
        bucket_id: str | None = None,
        upstream_account: str = "",
        is_stream: bool = False,
        is_cache: bool = False,
        usage: dict[str, Any] | None = None,
        error_type: str = "",
        error_message: str = "",
        save_payload: bool = False,
        request_payload: str | None = None,
        response_payload: str | None = None,
        now: float | None = None,
    ) -> int:
        ts = time.time() if now is None else float(now)
        pt_day = pt_date_key(ts)
        bid = bucket_id or resolve_bucket(model, self.list_buckets())
        pt_tok = int((usage or {}).get("prompt_tokens") or 0)
        ct_tok = int((usage or {}).get("completion_tokens") or 0)
        tt_tok = int((usage or {}).get("total_tokens") or (pt_tok + ct_tok))
        # Strict privacy isolation: NEVER store payload unless save_payload is explicitly True
        req_body = (request_payload[:32768] if request_payload else None) if save_payload else None
        resp_body = (response_payload[:65536] if response_payload else None) if save_payload else None
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute(
                    """
                    INSERT INTO request_logs
                    (ts, pt_date, key_id, key_name, discord_id, protocol, model, bucket_id,
                     upstream_account, status_code, duration_ms, is_stream, is_cache,
                     prompt_tokens, completion_tokens, total_tokens, error_type, error_message,
                     request_payload, response_payload)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ts,
                        pt_day,
                        key_id,
                        key_name,
                        discord_id,
                        protocol,
                        model,
                        bid,
                        upstream_account,
                        int(status_code),
                        round(float(duration_ms), 1),
                        1 if is_stream else 0,
                        1 if is_cache else 0,
                        pt_tok,
                        ct_tok,
                        tt_tok,
                        error_type[:80],
                        error_message[:500],
                        req_body,
                        resp_body,
                    ),
                )
                # Keep log table bounded (retain latest 50,000 rows)
                conn.execute(
                    """
                    DELETE FROM request_logs
                    WHERE id <= (SELECT id FROM request_logs ORDER BY id DESC LIMIT 1 OFFSET 50000)
                    """
                )
                conn.commit()
                return int(cur.lastrowid or 0)
            finally:
                conn.close()

    def query_logs(
        self,
        *,
        key_id: str | None = None,
        discord_id: str | None = None,
        model: str | None = None,
        search: str | None = None,
        limit: int = 100,
        include_payload: bool = False,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if key_id:
            clauses.append("key_id = ?")
            params.append(key_id)
        if discord_id:
            clauses.append("discord_id = ?")
            params.append(discord_id)
        if model:
            clauses.append("model = ?")
            params.append(model)
        if search:
            q = f"%{search.strip()}%"
            clauses.append("(key_name LIKE ? OR model LIKE ? OR error_message LIKE ? OR upstream_account LIKE ?)")
            params.extend([q, q, q, q])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        lim = max(1, min(int(limit), 500))
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(
                    f"SELECT * FROM request_logs {where} ORDER BY ts DESC LIMIT ?",
                    (*params, lim),
                ).fetchall()
                out = []
                for r in rows:
                    item = {
                        "id": int(r["id"]),
                        "ts": float(r["ts"]),
                        "pt_date": r["pt_date"],
                        "key_id": r["key_id"],
                        "key_name": r["key_name"],
                        "discord_id": r["discord_id"],
                        "protocol": r["protocol"],
                        "model": r["model"],
                        "bucket_id": r["bucket_id"],
                        "upstream_account": r["upstream_account"],
                        "status_code": int(r["status_code"]),
                        "duration_ms": float(r["duration_ms"]),
                        "is_stream": bool(r["is_stream"]),
                        "is_cache": bool(r["is_cache"]),
                        "prompt_tokens": int(r["prompt_tokens"]),
                        "completion_tokens": int(r["completion_tokens"]),
                        "total_tokens": int(r["total_tokens"]),
                        "error_type": r["error_type"],
                        "error_message": r["error_message"],
                        "has_payload": bool(r["request_payload"] or r["response_payload"]),
                    }
                    if include_payload:
                        item["request_payload"] = r["request_payload"]
                        item["response_payload"] = r["response_payload"]
                    out.append(item)
                return out
            finally:
                conn.close()

    def get_dashboard_summary(self, *, now: float | None = None) -> dict[str, Any]:
        ts = time.time() if now is None else float(now)
        pt_day = pt_date_key(ts)
        with self._lock:
            conn = self._connect()
            try:
                total_users = conn.execute("SELECT COUNT(*) FROM discord_users").fetchone()[0]
                banned_users = conn.execute(
                    "SELECT COUNT(*) FROM discord_users WHERE is_banned=1"
                ).fetchone()[0]
                total_keys = conn.execute("SELECT COUNT(*) FROM api_keys").fetchone()[0]
                active_keys = conn.execute(
                    "SELECT COUNT(*) FROM api_keys WHERE enabled=1"
                ).fetchone()[0]
                today_rows = conn.execute(
                    "SELECT bucket_id, SUM(success_count) AS s, SUM(error_count) AS e FROM daily_usage WHERE pt_date=? GROUP BY bucket_id",
                    (pt_day,),
                ).fetchall()
                by_bucket = {
                    str(r["bucket_id"]): {"success": int(r["s"] or 0), "error": int(r["e"] or 0)}
                    for r in today_rows
                    if str(r["bucket_id"]) != "__total__"
                }
                today_total = sum(v["success"] for v in by_bucket.values())
                today_errors = sum(v["error"] for v in by_bucket.values())
                return {
                    "pt_date": pt_day,
                    "seconds_until_reset": seconds_until_pt_midnight(ts),
                    "discord_users_total": int(total_users),
                    "discord_users_banned": int(banned_users),
                    "keys_total": int(total_keys),
                    "keys_active": int(active_keys),
                    "today_success": int(today_total),
                    "today_errors": int(today_errors),
                    "today_by_bucket": by_bucket,
                }
            finally:
                conn.close()

    # ------------------------------------------------------------------ Hot Backup for Painless VPS Migration

    def hot_backup(self, dest_file: str | Path) -> Path:
        """Perform an online consistent SQLite backup safe under active traffic."""
        dst = Path(dest_file)
        dst.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            src_conn = self._connect()
            dst_conn = sqlite3.connect(str(dst))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
        return dst


_GLOBAL_STORE: ZyStore | None = None
_STORE_LOCK = threading.Lock()


def get_store() -> ZyStore:
    global _GLOBAL_STORE
    with _STORE_LOCK:
        if _GLOBAL_STORE is None:
            _GLOBAL_STORE = ZyStore()
        return _GLOBAL_STORE


def reset_store_for_test(db_path: str | Path) -> ZyStore:
    global _GLOBAL_STORE
    with _STORE_LOCK:
        _GLOBAL_STORE = ZyStore(db_path)
        return _GLOBAL_STORE
