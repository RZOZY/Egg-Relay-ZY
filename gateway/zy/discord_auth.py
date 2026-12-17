"""Discord OAuth2 authentication with pluggable guild/role verification.

Phase 1 (active): OAuthGuildMemberProvider — uses standard OAuth2 scope `identify guilds`,
verifying target Discord server membership WITHOUT needing a Bot in the server.

Phase 2 (reserved): BotRoleTierProvider — pluggable provider ready to query
`/guilds/{guild_id}/members/{user_id}` with a read-only Bot token to assign quota tiers
by Discord Role IDs whenever server admin approval is granted.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

from .db import ZyStore, get_data_dir

DISCORD_API_BASE = "https://discord.com/api/v10"
DISCORD_AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
PORTAL_COOKIE_NAME = "zy_portal_session"


@dataclass
class GuildAuthResult:
    allowed: bool
    guild_id: str = ""
    roles: list[str] = field(default_factory=list)
    tier_id: str = "default"
    reason: str = ""


class GuildAuthProvider(Protocol):
    async def verify_membership(
        self,
        *,
        client: httpx.AsyncClient,
        access_token: str,
        discord_id: str,
        allowed_guild_ids: list[str],
        store: ZyStore,
    ) -> GuildAuthResult: ...


class OAuthGuildMemberProvider:
    """Default provider: zero-Bot verification via `GET /users/@me/guilds`."""

    async def verify_membership(
        self,
        *,
        client: httpx.AsyncClient,
        access_token: str,
        discord_id: str,
        allowed_guild_ids: list[str],
        store: ZyStore,
    ) -> GuildAuthResult:
        resp = await client.get(
            f"{DISCORD_API_BASE}/users/@me/guilds",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
        if resp.status_code != 200:
            return GuildAuthResult(
                allowed=False,
                reason=f"无法读取 Discord 服务器列表（HTTP {resp.status_code}），请重试。",
            )
        guilds = resp.json()
        if not isinstance(guilds, list):
            return GuildAuthResult(allowed=False, reason="Discord 服务器列表格式异常。")
        user_guild_ids = {str(g.get("id") or "").strip() for g in guilds if isinstance(g, dict)}
        if not allowed_guild_ids:
            # Admin hasn't restricted guild IDs yet -> allow with first guild if any
            first_gid = next(iter(user_guild_ids), "")
            return GuildAuthResult(allowed=True, guild_id=first_gid, tier_id="default")
        for gid in allowed_guild_ids:
            if gid in user_guild_ids:
                return GuildAuthResult(allowed=True, guild_id=gid, tier_id="default")
        gname = store.get_setting("discord_guild_name", "目标社区服务器") or "目标社区服务器"
        return GuildAuthResult(
            allowed=False,
            reason=f"你的 Discord 账号尚未加入「{gname}」，加入后再重新登录即可领取鸡蛋。",
        )


class BotRoleTierProvider:
    """Reserved provider: verifies guild membership AND maps Discord Roles to quota tiers."""

    def __init__(self, bot_token: str) -> None:
        self._bot_token = bot_token.strip()

    async def verify_membership(
        self,
        *,
        client: httpx.AsyncClient,
        access_token: str,
        discord_id: str,
        allowed_guild_ids: list[str],
        store: ZyStore,
    ) -> GuildAuthResult:
        if not self._bot_token or not allowed_guild_ids:
            return await OAuthGuildMemberProvider().verify_membership(
                client=client,
                access_token=access_token,
                discord_id=discord_id,
                allowed_guild_ids=allowed_guild_ids,
                store=store,
            )
        tiers = store.list_tiers()
        role_to_tier = {
            str(t["discord_role_id"]).strip(): t
            for t in tiers
            if t.get("discord_role_id")
        }
        for gid in allowed_guild_ids:
            resp = await client.get(
                f"{DISCORD_API_BASE}/guilds/{gid}/members/{discord_id}",
                headers={"Authorization": f"Bot {self._bot_token}"},
                timeout=15.0,
            )
            if resp.status_code == 200:
                member = resp.json() if resp.content else {}
                roles = [str(r) for r in (member.get("roles") or [])]
                matched = [role_to_tier[r] for r in roles if r in role_to_tier]
                matched.sort(key=lambda t: int(t.get("priority", 100)))
                chosen_tier = matched[0]["id"] if matched else "default"
                return GuildAuthResult(
                    allowed=True,
                    guild_id=gid,
                    roles=roles,
                    tier_id=chosen_tier,
                )
        gname = store.get_setting("discord_guild_name", "目标社区服务器") or "目标社区服务器"
        return GuildAuthResult(
            allowed=False,
            reason=f"未在「{gname}」成员列表中找到你的 Discord 账号。",
        )


def get_guild_auth_provider(store: ZyStore) -> GuildAuthProvider:
    mode = (store.get_setting("discord_auth_mode", "oauth_guild") or "oauth_guild").strip().lower()
    bot_token = (store.get_setting("discord_bot_token", "") or "").strip()
    if mode == "bot_role" and bot_token:
        return BotRoleTierProvider(bot_token)
    return OAuthGuildMemberProvider()


def parse_allowed_guild_ids(raw: str) -> list[str]:
    out: list[str] = []
    for part in str(raw or "").replace("\n", ",").replace(" ", ",").split(","):
        cleaned = part.strip()
        if cleaned and cleaned not in out:
            out.append(cleaned)
    return out


# ------------------------------------------------------------------ Signed Cookies & OAuth State


def _portal_secret() -> bytes:
    env_sec = (os.getenv("GATEWAY_PORTAL_SECRET") or "").strip()
    if env_sec:
        return env_sec.encode("utf-8")
    sec_file = get_data_dir() / "gateway" / ".portal_secret"
    if sec_file.is_file():
        val = sec_file.read_text(encoding="utf-8").strip()
        if val:
            return val.encode("utf-8")
    sec_file.parent.mkdir(parents=True, exist_ok=True)
    new_sec = secrets.token_hex(32)
    sec_file.write_text(new_sec, encoding="utf-8")
    return new_sec.encode("utf-8")


def _sign_payload(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(_portal_secret(), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def _verify_signed(token: str) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    b64, sig = token.rsplit(".", 1)
    expected = hmac.new(_portal_secret(), b64.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    pad = "=" * ((4 - len(b64) % 4) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(b64 + pad).decode("utf-8"))
        if not isinstance(data, dict):
            return None
        if float(data.get("exp") or 0) < time.time():
            return None
        return data
    except Exception:
        return None


def issue_oauth_state() -> str:
    return _sign_payload(
        {"n": secrets.token_hex(12), "exp": time.time() + 600.0}
    )


def verify_oauth_state(state: str) -> bool:
    return _verify_signed(state) is not None


def issue_portal_session(discord_id: str, ttl_seconds: int = 86400 * 7) -> str:
    return _sign_payload(
        {"did": str(discord_id), "exp": time.time() + float(ttl_seconds)}
    )


def parse_portal_session(cookie_val: str | None) -> str | None:
    data = _verify_signed(cookie_val or "")
    if not data:
        return None
    did = str(data.get("did") or "").strip()
    return did or None


def build_discord_authorize_url(
    *,
    client_id: str,
    redirect_uri: str,
    state: str,
) -> str:
    params = {
        "client_id": client_id.strip(),
        "redirect_uri": redirect_uri.strip(),
        "response_type": "code",
        "scope": "identify guilds",
        "state": state,
    }
    return f"{DISCORD_AUTHORIZE_URL}?{urlencode(params)}"


async def complete_discord_oauth(
    *,
    client: httpx.AsyncClient,
    store: ZyStore,
    code: str,
    redirect_uri: str,
) -> tuple[bool, str, dict[str, Any] | None, dict[str, Any] | None]:
    """Exchange OAuth code -> verify target Discord server -> issue/get user's bound API key."""
    client_id = store.get_setting("discord_client_id", "").strip()
    client_secret = store.get_setting("discord_client_secret", "").strip()
    if not client_id or not client_secret:
        return False, "管理员尚未配置 Discord OAuth2 Client ID / Secret。", None, None

    tok_resp = await client.post(
        f"{DISCORD_API_BASE}/oauth2/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15.0,
    )
    if tok_resp.status_code != 200:
        return False, f"Discord 授权码换取令牌失败（HTTP {tok_resp.status_code}），请重新登录。", None, None
    tok_json = tok_resp.json()
    access_token = str(tok_json.get("access_token") or "").strip()
    if not access_token:
        return False, "Discord 未返回有效的 access_token。", None, None

    me_resp = await client.get(
        f"{DISCORD_API_BASE}/users/@me",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=15.0,
    )
    if me_resp.status_code != 200:
        return False, f"读取 Discord 用户信息失败（HTTP {me_resp.status_code}）。", None, None
    me = me_resp.json()
    discord_id = str(me.get("id") or "").strip()
    username = str(me.get("username") or "").strip()
    global_name = str(me.get("global_name") or username).strip()
    avatar = str(me.get("avatar") or "").strip()
    if not discord_id:
        return False, "无法识别 Discord 用户 ID。", None, None

    allowed_guilds = parse_allowed_guild_ids(
        store.get_setting("discord_allowed_guild_ids", "")
    )
    provider = get_guild_auth_provider(store)
    auth_res = await provider.verify_membership(
        client=client,
        access_token=access_token,
        discord_id=discord_id,
        allowed_guild_ids=allowed_guilds,
        store=store,
    )
    if not auth_res.allowed:
        return False, auth_res.reason or "未通过社区服务器成员核验。", None, None

    user, key_row = store.issue_or_get_discord_key(
        discord_id=discord_id,
        username=username,
        global_name=global_name,
        avatar=avatar,
        guild_id=auth_res.guild_id,
        roles=auth_res.roles or None,
        resolved_tier_id=auth_res.tier_id if auth_res.roles else None,
    )
    if user.get("is_banned"):
        reason = f"（{user['ban_reason']}）" if user.get("ban_reason") else ""
        return False, f"你的账号已被管理员限制使用公益站{reason}。", user, None
    return True, "ok", user, key_row
