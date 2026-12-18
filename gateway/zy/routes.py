"""FastAPI router wiring Egg-Relay-ZY Community Portal, Discord OAuth2, and Admin APIs."""

from __future__ import annotations

import asyncio
import io
import json
import time
import zipfile
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import httpx
from fastapi import APIRouter, File, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from . import backup_mgr, discord_auth, local_login_script, mihomo_mgr, vps_monitor, web_login
from .admin_zy_ui import ADMIN_ZY_HTML
from .db import UNLIMITED, get_store
from .portal_ui import PORTAL_HTML
from .time_utils import seconds_until_pt_midnight


def build_zy_router(
    *,
    get_http_client: Callable[[], httpx.AsyncClient | None],
    require_admin_api: Callable[[Request], Response | None],
    admin_cookie_ok: Callable[[Request], bool],
    get_admin_csrf: Callable[[Request], str],
    get_upstream_url: Callable[[], str],
    get_upstream_admin_token: Callable[[], str],
    is_https_request: Callable[[Request], bool],
) -> APIRouter:
    router = APIRouter()

    def _public_origin(request: Request) -> str:
        store = get_store()
        configured = store.get_setting("public_base_url", "").strip().rstrip("/")
        if configured:
            return configured
        proto = "https" if is_https_request(request) else request.url.scheme
        host = request.headers.get("host") or request.url.netloc
        return f"{proto}://{host}".rstrip("/")

    def _redirect_uri(request: Request) -> str:
        store = get_store()
        cfg = store.get_setting("discord_redirect_uri", "").strip()
        if cfg:
            return cfg
        return f"{_public_origin(request)}/auth/discord/callback"

    async def _fetch_upstream_matrix() -> dict[str, Any] | None:
        client = get_http_client()
        if client is None:
            return None
        hdrs: dict[str, str] = {"X-Relay-Source": "egg-relay-zy"}
        tok = get_upstream_admin_token()
        if tok:
            hdrs["Authorization"] = f"Bearer {tok}"
        try:
            r = await client.get(
                f"{get_upstream_url().rstrip('/')}/rotation/matrix",
                headers=hdrs,
                timeout=3.5,
            )
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        return None

    # ==================================================================
    # 1. Public Community Charity Portal & Discord OAuth2
    # ==================================================================

    @router.get("/", response_class=HTMLResponse)
    @router.get("/portal", response_class=HTMLResponse)
    async def portal_home(request: Request) -> Response:
        return HTMLResponse(PORTAL_HTML)

    @router.get("/api/portal/status")
    async def portal_status(request: Request) -> Any:
        store = get_store()
        buckets = store.list_buckets()
        matrix = await _fetch_upstream_matrix()
        pool_totals = (matrix or {}).get("pool_totals") or {}

        out_buckets = []
        for b in buckets:
            if not b.get("enabled", True):
                continue
            bid = b["id"]
            patterns = [p.lower() for p in (b.get("match_patterns") or [])]
            # Aggregate sanitized upstream availability across models matching this bucket
            lim_sum = 0
            rem_sum = 0
            avail_accs = 0
            for m_name, pt in pool_totals.items():
                ml = str(m_name).lower()
                if any(pat in ml for pat in patterns) or bid.lower() in ml:
                    lim_sum += int(pt.get("limit") or 0)
                    rem_sum += int(pt.get("remaining") or 0)
                    avail_accs = max(avail_accs, int(pt.get("available_accounts") or 0))
            if matrix is None:
                health = "ok"
                rem_pct = None
            elif avail_accs <= 0:
                health = "down"
                rem_pct = 0
            else:
                rem_pct = round((rem_sum / max(1, lim_sum)) * 100.0, 1) if lim_sum > 0 else 100.0
                health = "ok" if rem_pct >= 20 else "busy"

            out_buckets.append(
                {
                    "id": bid,
                    "display_name": b["display_name"],
                    "default_daily_limit": b["default_daily_limit"],
                    "health": health,
                    "pool_remaining_pct": rem_pct,
                }
            )

        return {
            "site_title": store.get_setting("site_title", "雲妈小锅饭"),
            "site_announcement": store.get_setting("site_announcement", ""),
            "discord_guild_name": store.get_setting("discord_guild_name", "类脑服务器"),
            "discord_guild_invite_url": store.get_setting("discord_guild_invite_url", ""),
            "public_base_url": _public_origin(request),
            "seconds_until_reset": seconds_until_pt_midnight(),
            "buckets": out_buckets,
        }

    @router.get("/api/portal/me")
    async def portal_me(request: Request) -> Any:
        did = discord_auth.parse_portal_session(
            request.cookies.get(discord_auth.PORTAL_COOKIE_NAME)
        )
        if not did:
            return {"logged_in": False}
        store = get_store()
        user = store.get_discord_user(did)
        if not user:
            return {"logged_in": False}
        keys = [k for k in store.list_keys() if k.get("owner_type") == "discord" and k.get("discord_id") == did]
        if not keys:
            user, key_row = store.issue_or_get_discord_key(
                discord_id=did,
                username=user["username"],
                global_name=user["global_name"],
                avatar=user["avatar"],
                guild_id=user["guild_id"],
            )
        else:
            key_row = keys[0]
        return {
            "logged_in": True,
            "user": {
                "discord_id": user["discord_id"],
                "username": user["username"],
                "global_name": user["global_name"],
                "tier_id": user["tier_id"],
                "is_banned": user["is_banned"],
            },
            "key": {
                "key_value": key_row["key_value"],
                "key_preview": key_row["key_preview"],
                "enabled": key_row["enabled"],
                "save_payload": key_row["save_payload"],
            },
            "quota": store.get_quota_snapshot_for_key(key_row),
        }

    @router.post("/api/portal/rotate-key")
    async def portal_rotate_key(request: Request) -> Any:
        did = discord_auth.parse_portal_session(
            request.cookies.get(discord_auth.PORTAL_COOKIE_NAME)
        )
        if not did:
            return JSONResponse({"ok": False, "message": "请先登录 Discord"}, status_code=401)
        store = get_store()
        user = store.get_discord_user(did)
        if not user or user.get("is_banned"):
            return JSONResponse({"ok": False, "message": "账号状态异常，无法重置"}, status_code=403)
        new_key = store.rotate_discord_key(did)
        if not new_key:
            return JSONResponse({"ok": False, "message": "未找到绑定的密钥"}, status_code=404)
        return {
            "ok": True,
            "key": {
                "key_value": new_key["key_value"],
                "key_preview": new_key["key_preview"],
            },
        }

    @router.post("/api/portal/lookup-key")
    async def portal_lookup_key(request: Request) -> Any:
        try:
            body = await request.json()
        except Exception:
            body = {}
        raw_key = str((body or {}).get("key") or "").strip()
        if not raw_key:
            return JSONResponse({"ok": False, "message": "请输入 API Key"}, status_code=400)
        store = get_store()
        krow = store.get_key_by_value(raw_key)
        if not krow:
            return JSONResponse({"ok": False, "message": "未找到该 API Key"}, status_code=404)
        return {
            "ok": True,
            "name": krow["name"],
            "quota": store.get_quota_snapshot_for_key(krow),
        }

    @router.get("/auth/discord/login")
    async def discord_login(request: Request) -> Response:
        store = get_store()
        client_id = store.get_setting("discord_client_id", "").strip()
        if not client_id:
            msg = quote("管理员尚未配置 Discord OAuth2 应用，请联系管理员在后台设置。")
            return RedirectResponse(url=f"/portal?error={msg}", status_code=302)
        state = discord_auth.issue_oauth_state()
        url = discord_auth.build_discord_authorize_url(
            client_id=client_id,
            redirect_uri=_redirect_uri(request),
            state=state,
        )
        return RedirectResponse(url=url, status_code=302)

    @router.get("/auth/discord/callback")
    async def discord_callback(request: Request, code: str = "", state: str = "", error: str = "") -> Response:
        if error:
            return RedirectResponse(url=f"/portal?error={quote('Discord 授权已取消: ' + error)}", status_code=302)
        if not code or not discord_auth.verify_oauth_state(state):
            return RedirectResponse(url=f"/portal?error={quote('登录状态已失效，请重新点击 Discord 登录。')}", status_code=302)
        client = get_http_client()
        if client is None:
            return RedirectResponse(url=f"/portal?error={quote('网关尚未初始化完成，请稍后重试。')}", status_code=302)
        store = get_store()
        ok, msg, user, _key = await discord_auth.complete_discord_oauth(
            client=client,
            store=store,
            code=code,
            redirect_uri=_redirect_uri(request),
        )
        if not ok or user is None:
            return RedirectResponse(url=f"/portal?error={quote(msg)}", status_code=302)
        session_val = discord_auth.issue_portal_session(user["discord_id"])
        resp = RedirectResponse(url="/portal", status_code=302)
        resp.set_cookie(
            key=discord_auth.PORTAL_COOKIE_NAME,
            value=session_val,
            max_age=86400 * 7,
            httponly=True,
            samesite="lax",
            secure=is_https_request(request),
        )
        return resp

    @router.post("/auth/discord/logout")
    async def discord_logout() -> Response:
        resp = RedirectResponse(url="/portal", status_code=302)
        resp.delete_cookie(discord_auth.PORTAL_COOKIE_NAME)
        return resp

    # ==================================================================
    # 2. Unified Egg-Relay-ZY Admin Console & APIs
    # ==================================================================

    @router.get("/admin/zy", response_class=HTMLResponse)
    async def admin_zy_page(request: Request) -> Response:
        if not admin_cookie_ok(request):
            return RedirectResponse(url="/login", status_code=302)
        return HTMLResponse(ADMIN_ZY_HTML)

    @router.get("/__zy/admin/csrf")
    async def admin_csrf(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        return {"csrf": get_admin_csrf(request)}

    @router.get("/__zy/admin/overview")
    async def admin_overview(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        store = get_store()
        services = (
            await vps_monitor.check_services_health(
                client,
                upstream_url=get_upstream_url(),
                mihomo_api_url=mihomo_mgr.mihomo_controller_url(),
            )
            if client is not None
            else {}
        )
        matrix = await _fetch_upstream_matrix()
        return {
            "vps": vps_monitor.get_vps_metrics(),
            "services": services,
            "summary": store.get_dashboard_summary(),
            "matrix": matrix,
        }

    @router.post("/__zy/admin/rotator/strategy")
    async def admin_set_rotator_strategy(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        body = await request.json()
        hdrs: dict[str, str] = {"X-Relay-Source": "egg-relay-zy"}
        tok = get_upstream_admin_token()
        if tok:
            hdrs["Authorization"] = f"Bearer {tok}"
        try:
            r = await client.post(
                f"{get_upstream_url().rstrip('/')}/rotation/strategy",
                headers=hdrs,
                json={"strategy": body.get("strategy")},
                timeout=5.0,
            )
            return JSONResponse(r.json(), status_code=r.status_code)
        except Exception as exc:
            return JSONResponse({"detail": f"无法连接上游: {exc}"}, status_code=502)

    @router.get("/__zy/admin/keys-overview")
    async def admin_keys_overview(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        store = get_store()
        return {
            "buckets": store.list_buckets(),
            "tiers": store.list_tiers(),
            "discord_users": store.list_discord_users(),
            "keys": store.list_keys(),
        }

    @router.post("/__zy/admin/buckets")
    async def admin_upsert_bucket(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json()
        b = get_store().upsert_bucket(
            str(body.get("id") or "").strip(),
            display_name=body.get("display_name"),
            match_patterns=body.get("match_patterns"),
            default_daily_limit=body.get("default_daily_limit"),
            enabled=body.get("enabled", True),
        )
        return {"ok": True, "bucket": b}

    @router.post("/__zy/admin/keys")
    async def admin_create_key(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json()
        exp_hours = body.get("expires_in_hours")
        expires_at = (time.time() + float(exp_hours) * 3600.0) if exp_hours else None
        k = get_store().create_manual_key(
            name=str(body.get("name") or "friend"),
            expires_at=expires_at,
            total_limit=int(body.get("total_limit", UNLIMITED)),
            daily_total_override=body.get("daily_total_override"),
            bucket_limits_override=body.get("bucket_limits_override"),
            rpm_override=body.get("rpm_override"),
            allowed_models=body.get("allowed_models") or [],
            allowed_account_tiers=body.get("allowed_account_tiers") or [],
            save_payload=bool(body.get("save_payload", False)),
        )
        return {"ok": True, "key": k}

    @router.patch("/__zy/admin/keys/{key_row_id}")
    async def admin_patch_key(request: Request, key_row_id: int) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json()
        updated = get_store().update_key(key_row_id, body or {})
        if not updated:
            return JSONResponse({"detail": "Key 不存在"}, status_code=404)
        return {"ok": True, "key": updated}

    @router.delete("/__zy/admin/keys/{key_row_id}")
    async def admin_delete_key(request: Request, key_row_id: int) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        ok = get_store().delete_key(key_row_id)
        if not ok:
            return JSONResponse({"detail": "Key 不存在"}, status_code=404)
        return {"ok": True}

    @router.patch("/__zy/admin/discord-users/{discord_id}")
    async def admin_patch_discord_user(request: Request, discord_id: str) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json()
        updated = get_store().update_discord_user(discord_id, body or {})
        if not updated:
            return JSONResponse({"detail": "用户不存在"}, status_code=404)
        return {"ok": True, "user": updated}

    @router.get("/__zy/admin/logs")
    async def admin_logs(request: Request, limit: int = 120, search: str = "") -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        items = get_store().query_logs(search=search or None, limit=limit, include_payload=False)
        return {"items": items}

    @router.get("/__zy/admin/settings")
    async def admin_get_settings(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        return get_store().get_all_settings(mask_secrets=True)

    @router.post("/__zy/admin/settings")
    async def admin_set_settings(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json()
        get_store().set_settings(body or {})
        return {"ok": True}

    # ------------------------------------------------------------------ Mihomo Clash APIs

    @router.get("/__zy/admin/mihomo/status")
    async def admin_mihomo_status(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        return await mihomo_mgr.get_mihomo_status(client)

    @router.post("/__zy/admin/mihomo/subscribe")
    async def admin_mihomo_subscribe(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        body = await request.json()
        url = str((body or {}).get("url") or "").strip()
        try:
            res = await mihomo_mgr.import_subscription(client, url)
            get_store().set_settings({"mihomo_subscription_url": url})
            return res
        except Exception as exc:
            return JSONResponse({"detail": str(exc)}, status_code=400)

    @router.post("/__zy/admin/mihomo/select")
    async def admin_mihomo_select(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        body = await request.json()
        name = str((body or {}).get("name") or "").strip()
        ok, msg = await mihomo_mgr.select_mihomo_node(client, name)
        if ok:
            get_store().set_settings({"mihomo_selected_node": name})
        return JSONResponse({"ok": ok, "message": msg}, status_code=200 if ok else 400)

    @router.post("/__zy/admin/mihomo/test-delay")
    async def admin_mihomo_test_delay(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        delays = await mihomo_mgr.test_nodes_delay(client)
        return {"ok": True, "delays": delays}

    # ------------------------------------------------------------------ Native Upstream Account Pool & Extension Download

    def _up_headers() -> dict[str, str]:
        hdrs: dict[str, str] = {"X-Relay-Source": "egg-relay-zy"}
        tok = get_upstream_admin_token()
        if tok:
            hdrs["Authorization"] = f"Bearer {tok}"
        return hdrs

    @router.get("/__zy/admin/accounts")
    async def admin_list_accounts(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        try:
            r_acc = await client.get(
                f"{get_upstream_url().rstrip('/')}/api/accounts",
                headers=_up_headers(),
                timeout=5.0,
            )
            r_rot = await client.get(
                f"{get_upstream_url().rstrip('/')}/rotation",
                headers=_up_headers(),
                timeout=5.0,
            )
            accounts = r_acc.json() if r_acc.status_code == 200 else []
            rot_accounts = (r_rot.json() or {}).get("accounts") or {} if r_rot.status_code == 200 else {}
            if isinstance(accounts, list):
                for a in accounts:
                    if isinstance(a, dict):
                        st = rot_accounts.get(str(a.get("id") or "")) or {}
                        a["session_expired"] = bool(st.get("session_expired", False))
                        a["today_total_requests"] = int(st.get("today_total_requests") or 0)
                        a["today_total_tokens"] = int(st.get("today_total_tokens") or 0)
                        a["cooldown_remaining"] = int(st.get("cooldown_remaining") or 0)
            return {"ok": True, "accounts": accounts}
        except Exception as exc:
            return JSONResponse({"detail": f"连接上游账号池失败: {exc}"}, status_code=502)

    @router.post("/__zy/admin/accounts/probe-import")
    async def admin_probe_import_accounts(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        body = await request.json()
        cookies_raw = str((body or {}).get("cookies") or "").strip()
        name_prefix = str((body or {}).get("name_prefix") or "Google Account").strip()
        if not cookies_raw:
            return JSONResponse({"detail": "请先粘贴 Cookie 内容"}, status_code=400)
        try:
            r = await client.post(
                f"{get_upstream_url().rstrip('/')}/api/accounts/probe-import",
                headers=_up_headers(),
                json={"cookies": cookies_raw, "name_prefix": name_prefix},
                timeout=35.0,
            )
            data = r.json() if r.content else {}
            return JSONResponse(data, status_code=r.status_code)
        except Exception as exc:
            return JSONResponse({"detail": f"导入探测失败: {exc}"}, status_code=502)

    @router.post("/__zy/admin/accounts/{account_id}/action")
    async def admin_account_action(request: Request, account_id: str) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        body = await request.json()
        action = str((body or {}).get("action") or "").strip()
        base = get_upstream_url().rstrip("/")
        try:
            if action == "toggle":
                r = await client.post(f"{base}/api/accounts/{account_id}/toggle", headers=_up_headers(), timeout=10.0)
            elif action == "detect_tier":
                r = await client.post(f"{base}/api/accounts/{account_id}/detect-tier", headers=_up_headers(), timeout=20.0)
            elif action == "rotate_cookies":
                r = await client.post(f"{base}/api/accounts/{account_id}/rotate-cookies", headers=_up_headers(), timeout=20.0)
            elif action == "clear_cooldown":
                r = await client.post(
                    f"{base}/rotation/clear-cooldown",
                    headers=_up_headers(),
                    json={"account_id": account_id},
                    timeout=10.0,
                )
            elif action == "delete":
                r = await client.delete(f"{base}/api/accounts/{account_id}", headers=_up_headers(), timeout=10.0)
            else:
                return JSONResponse({"detail": f"不支持的操作: {action}"}, status_code=400)
            return JSONResponse(r.json() if r.content else {"ok": r.status_code < 400}, status_code=r.status_code)
        except Exception as exc:
            return JSONResponse({"detail": f"上游操作失败: {exc}"}, status_code=502)

    @router.get("/__zy/admin/accounts/local-login-bat")
    async def admin_download_local_login_bat(request: Request, name_prefix: str = "Google") -> Response:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        tok_info = local_login_script.issue_sync_token(ttl_seconds=600, name_prefix=name_prefix)
        proto = "https" if is_https_request(request) else request.url.scheme
        host = request.headers.get("host") or request.url.netloc
        gw_url = f"{proto}://{host}".rstrip("/")
        bat_content = local_login_script.render_windows_bat(
            gateway_url=gw_url,
            sync_token=tok_info["token"],
            name_prefix=name_prefix,
        )
        return Response(
            content=bat_content.encode("utf-8"),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": 'attachment; filename="egg-relay-local-login.bat"',
                "Cache-Control": "no-store",
            },
        )

    @router.post("/__zy/admin/accounts/sync-by-token")
    async def admin_sync_accounts_by_token(request: Request) -> Any:
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"detail": "无效的 JSON 请求"}, status_code=400)
        sync_token = str((body or {}).get("sync_token") or "").strip()
        cookies_raw = str((body or {}).get("cookies") or "").strip()
        tok_info = local_login_script.consume_sync_token(sync_token, burn=False)
        if tok_info is None:
            return JSONResponse(
                {"detail": "同步令牌无效或已过期（有效期 10 分钟），请回到后台重新下载一次脚本。"},
                status_code=401,
            )
        if not cookies_raw:
            return JSONResponse({"detail": "缺少 Cookie 数据"}, status_code=400)
        name_prefix = str((body or {}).get("name_prefix") or tok_info.get("name_prefix") or "Google").strip()
        try:
            r = await client.post(
                f"{get_upstream_url().rstrip('/')}/api/accounts/probe-import",
                headers=_up_headers(),
                json={"cookies": cookies_raw, "name_prefix": name_prefix},
                timeout=40.0,
            )
            data = r.json() if r.content else {}
            if r.status_code == 200:
                local_login_script.consume_sync_token(sync_token, burn=True)
            else:
                try:
                    parsed_c = json.loads(cookies_raw)
                    c_names = sorted({str(c.get("name") or "") for c in parsed_c if isinstance(c, dict)}) if isinstance(parsed_c, list) else []
                except Exception:
                    c_names = []
                print(f"[zy-sync] probe-import failed HTTP {r.status_code}, cookie_names={c_names}, resp={data}", flush=True)
            return JSONResponse(data, status_code=r.status_code)
        except Exception as exc:
            return JSONResponse({"detail": f"上游导入探测失败: {exc}"}, status_code=502)

    @router.get("/__zy/admin/extension/download")
    async def admin_download_extension(request: Request) -> Response:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        ext_dir = Path(__file__).resolve().parents[2] / "extension" / "edge-cookie-sync"
        if not ext_dir.is_dir():
            return JSONResponse({"detail": "未找到内置浏览器插件目录"}, status_code=404)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(ext_dir.rglob("*")):
                if item.is_file():
                    arc = f"egg-relay-cookie-sync/{item.relative_to(ext_dir).as_posix()}"
                    zf.write(item, arcname=arc)
        return Response(
            content=buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="egg-relay-cookie-sync-extension.zip"'},
        )

    @router.get("/__zy/admin/tier-reference")
    async def admin_tier_reference(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        matrix = await _fetch_upstream_matrix()
        # Build live Google AI Studio reference table from real upstream ListModels + config.yaml
        live_rows = [
            {"model_id": "gemini-4-carbon", "family": "4C · Gemini 4 Carbon", "min_tier": "Ultra", "free": "—", "plus": "—", "pro": "—", "ultra": "150 次 / 20M tok"},
            {"model_id": "gemini-4-neon", "family": "4N · Gemini 4 Neon", "min_tier": "Pro+", "free": "—", "plus": "—", "pro": "50 次 / 15M tok", "ultra": "100 次 / 20M tok"},
            {"model_id": "gemini-4-hydrogen", "family": "4H · Gemini 4 Hydrogen", "min_tier": "Free+", "free": "50 次 / 10M tok", "plus": "50 次 / 10M tok", "pro": "100 次 / 25M tok", "ultra": "150 次 / 35M tok"},
            {"model_id": "gemini-3.1-pro-preview", "family": "Gemini 3.1 Pro Preview", "min_tier": "Pro+", "free": "—", "plus": "—", "pro": "50 次 / 13M tok", "ultra": "100 次 / 16M tok"},
            {"model_id": "gemini-3.8-flash", "family": "Gemini 3.8 Flash (含 Latest)", "min_tier": "Free+", "free": "50 次 / 5M tok", "plus": "100 次 / 10M tok", "pro": "100 次 / 25M tok", "ultra": "150 次 / 30M tok"},
            {"model_id": "gemini-3.6-flash", "family": "Gemini 3.6 Flash", "min_tier": "Pro+", "free": "—", "plus": "—", "pro": "100 次 / 25M tok", "ultra": "150 次 / 30M tok"},
            {"model_id": "gemini-3.5-flash-lite", "family": "Gemini 3.5 Flash Lite", "min_tier": "Free+", "free": "100 次 / 11M tok", "plus": "100 次 / 10M tok", "pro": "100 次 / 25M tok", "ultra": "150 次 / 30M tok"},
            {"model_id": "gemini-3.1-flash-lite", "family": "Gemini 3.1 Flash Lite", "min_tier": "Free+", "free": "100 次 / 5M tok", "plus": "100 次 / 10M tok", "pro": "100 次 / 11M tok", "ultra": "150 次 / 15M tok"},
            {"model_id": "gemini-3-flash-preview", "family": "Gemini 3 Flash Preview", "min_tier": "Pro+", "free": "—", "plus": "—", "pro": "100 次 / 11M tok", "ultra": "150 次 / 15M tok"},
            {"model_id": "gemini-nano-banana-3", "family": "Nano Banana 3 / 2 / Pro 生图", "min_tier": "Pro+", "free": "—", "plus": "—", "pro": "50 次", "ultra": "200 次"},
            {"model_id": "gemma-4-31b-it", "family": "Gemma 4 (31B / 26B)", "min_tier": "Free+", "free": "20 次", "plus": "50 次", "pro": "50 次", "ultra": "200 次"},
        ]
        # Probe live discovered models from upstream /v1beta/models to mark live availability
        live_ids: set[str] = set()
        client = get_http_client()
        if client is not None:
            try:
                r = await client.get(
                    f"{get_upstream_url().rstrip('/')}/v1beta/models",
                    headers=_up_headers(),
                    timeout=5.0,
                )
                if r.status_code == 200:
                    for item in (r.json() or {}).get("models") or []:
                        raw_n = str(item.get("name") or "").removeprefix("models/")
                        if raw_n and not raw_n.startswith(("抗截断-", "流式扛截断-")):
                            live_ids.add(raw_n)
            except Exception:
                pass
        for row in live_rows:
            row["live_discovered"] = (row["model_id"] in live_ids) if live_ids else None
        return {
            "buckets": get_store().list_buckets(),
            "tier_quotas": (matrix or {}).get("tier_quotas") or {},
            "live_model_count": len(live_ids),
            "reference_rows": live_rows,
        }

    # ------------------------------------------------------------------ Native Independent Upstreams (赠金 / 外部 API)

    async def _proxy_upstreams_req(
        request: Request, method: str, path: str, *, json_body: Any = None, timeout: float = 15.0
    ) -> Response:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        try:
            r = await client.request(
                method,
                f"{get_upstream_url().rstrip('/')}{path}",
                headers=_up_headers(),
                json=json_body,
                timeout=timeout,
            )
            data = r.json() if r.content else {"ok": r.status_code < 400}
            return JSONResponse(data, status_code=r.status_code)
        except Exception as exc:
            return JSONResponse({"detail": f"独立上游请求失败: {exc}"}, status_code=502)

    @router.get("/__zy/admin/upstreams")
    async def admin_list_upstreams(request: Request) -> Response:
        return await _proxy_upstreams_req(request, "GET", "/api/upstreams")

    @router.post("/__zy/admin/upstreams")
    async def admin_create_upstream(request: Request) -> Response:
        body = await request.json()
        return await _proxy_upstreams_req(request, "POST", "/api/upstreams", json_body=body, timeout=25.0)

    @router.put("/__zy/admin/upstreams/{upstream_id}")
    async def admin_update_upstream(request: Request, upstream_id: str) -> Response:
        body = await request.json()
        return await _proxy_upstreams_req(request, "PUT", f"/api/upstreams/{quote(upstream_id, safe='')}", json_body=body, timeout=25.0)

    @router.delete("/__zy/admin/upstreams/{upstream_id}")
    async def admin_delete_upstream(request: Request, upstream_id: str) -> Response:
        return await _proxy_upstreams_req(request, "DELETE", f"/api/upstreams/{quote(upstream_id, safe='')}")

    @router.post("/__zy/admin/upstreams/{upstream_id}/refresh")
    async def admin_refresh_upstream(request: Request, upstream_id: str) -> Response:
        return await _proxy_upstreams_req(request, "POST", f"/api/upstreams/{quote(upstream_id, safe='')}/refresh", timeout=25.0)

    # ------------------------------------------------------------------ Live Official AI Studio Web Login (CDP Screencast)

    @router.get("/__zy/admin/weblogin/status")
    async def admin_weblogin_status(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        return web_login.web_login_manager.status()

    @router.post("/__zy/admin/weblogin/start")
    async def admin_weblogin_start(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json() if (await request.body()) else {}
        use_proxy = bool((body or {}).get("use_proxy", True))
        proxy_url = f"http://127.0.0.1:{mihomo_mgr.mihomo_proxy_port()}"
        try:
            info = await web_login.web_login_manager.start(
                use_proxy=use_proxy,
                proxy_url=proxy_url,
            )
            return {"ok": True, "viewport": info["viewport"], "page_url": info.get("page_url", "")}
        except Exception as exc:
            return JSONResponse({"detail": str(exc)}, status_code=500)

    @router.post("/__zy/admin/weblogin/stop")
    async def admin_weblogin_stop(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        await web_login.web_login_manager.stop()
        return {"ok": True}

    @router.post("/__zy/admin/weblogin/capture")
    async def admin_weblogin_capture(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        client = get_http_client()
        if client is None:
            return JSONResponse({"detail": "client not ready"}, status_code=503)
        body = await request.json() if (await request.body()) else {}
        name_prefix = str((body or {}).get("name_prefix") or "Google").strip()
        try:
            cookies, page_url = await web_login.web_login_manager.grab_google_cookies()
        except Exception as exc:
            return JSONResponse({"detail": f"读取浏览器 Cookie 失败: {exc}"}, status_code=502)
        if not web_login.has_aistudio_auth_cookies(cookies):
            return JSONResponse(
                {"detail": "尚未检测到完整 Google 登录态，请先在画面中完成登录并进入 AI Studio 主界面。"},
                status_code=400,
            )
        try:
            r = await client.post(
                f"{get_upstream_url().rstrip('/')}/api/accounts/probe-import",
                headers=_up_headers(),
                json={"cookies": json.dumps(cookies, ensure_ascii=False), "name_prefix": name_prefix},
                timeout=35.0,
            )
            data = r.json() if r.content else {}
            if r.status_code == 200:
                await web_login.web_login_manager.stop()
            return JSONResponse(data, status_code=r.status_code)
        except Exception as exc:
            return JSONResponse({"detail": f"自动导入账号失败: {exc}"}, status_code=502)

    @router.websocket("/__zy/admin/weblogin/ws")
    async def admin_weblogin_ws(ws: WebSocket) -> None:
        if not admin_cookie_ok(ws):  # type: ignore[arg-type]
            await ws.close(code=4401)
            return
        await ws.accept()
        import websockets as cdp_ws_lib

        try:
            info = await web_login.web_login_manager._get_target_info()
            page_ws_url = info.get("page_ws")
            if not page_ws_url:
                await ws.send_json({"type": "error", "message": "登录浏览器未启动"})
                await ws.close()
                return
        except Exception as exc:
            await ws.send_json({"type": "error", "message": str(exc)})
            await ws.close()
            return

        seq = 10

        async def cdp_send(cdp_conn: Any, method: str, params: dict[str, Any] | None = None) -> int:
            nonlocal seq
            seq += 1
            await cdp_conn.send(json.dumps({"id": seq, "method": method, "params": params or {}}))
            return seq

        try:
            async with cdp_ws_lib.connect(page_ws_url, max_size=64 * 1024 * 1024) as cdp:
                await cdp_send(cdp, "Page.enable")
                await cdp_send(cdp, "Network.enable")
                await cdp_send(
                    cdp,
                    "Emulation.setDeviceMetricsOverride",
                    {
                        "width": web_login.VIEWPORT_W,
                        "height": web_login.VIEWPORT_H,
                        "deviceScaleFactor": 1,
                        "mobile": False,
                    },
                )
                await cdp_send(
                    cdp,
                    "Page.startScreencast",
                    {
                        "format": "jpeg",
                        "quality": 75,
                        "maxWidth": web_login.VIEWPORT_W,
                        "maxHeight": web_login.VIEWPORT_H,
                        "everyNthFrame": 1,
                    },
                )

                async def cdp_to_browser() -> None:
                    while True:
                        raw = await cdp.recv()
                        msg = json.loads(raw)
                        method = msg.get("method")
                        if method == "Page.screencastFrame":
                            p = msg.get("params") or {}
                            sid = p.get("sessionId")
                            if sid is not None:
                                await cdp_send(cdp, "Page.screencastFrameAck", {"sessionId": sid})
                            await ws.send_json({"type": "frame", "data": p.get("data", "")})
                        elif method == "Page.frameNavigated":
                            fr = (msg.get("params") or {}).get("frame") or {}
                            if not fr.get("parentId") and fr.get("url"):
                                await ws.send_json({"type": "url", "url": fr["url"]})

                async def browser_to_cdp() -> None:
                    while True:
                        ev = await ws.receive_json()
                        web_login.web_login_manager.touch()
                        t = ev.get("type")
                        if t == "mouse":
                            await cdp_send(
                                cdp,
                                "Input.dispatchMouseEvent",
                                {
                                    "type": ev.get("eventType", "mouseMoved"),
                                    "x": float(ev.get("x", 0)),
                                    "y": float(ev.get("y", 0)),
                                    "button": ev.get("button", "left"),
                                    "clickCount": int(ev.get("clickCount", 1)),
                                    "deltaX": float(ev.get("deltaX", 0)),
                                    "deltaY": float(ev.get("deltaY", 0)),
                                },
                            )
                        elif t == "key":
                            params: dict[str, Any] = {
                                "type": ev.get("eventType", "keyDown"),
                                "key": ev.get("key", ""),
                                "code": ev.get("code", ""),
                                "windowsVirtualKeyCode": int(ev.get("keyCode", 0)),
                            }
                            if ev.get("text"):
                                params["text"] = ev["text"]
                            await cdp_send(cdp, "Input.dispatchKeyEvent", params)
                        elif t == "insertText":
                            txt = str(ev.get("text") or "")
                            if txt:
                                await cdp_send(cdp, "Input.insertText", {"text": txt})
                        elif t == "navigate":
                            target_url = str(ev.get("url") or "").strip()
                            if target_url.startswith(("http://", "https://")):
                                await cdp_send(cdp, "Page.navigate", {"url": target_url})
                        elif t == "back":
                            await cdp_send(cdp, "Runtime.evaluate", {"expression": "history.back()"})
                        elif t == "reload":
                            await cdp_send(cdp, "Page.reload")

                async def cookie_watcher() -> None:
                    while True:
                        await asyncio.sleep(2.5)
                        if not web_login.web_login_manager.is_running():
                            return
                        try:
                            cookies, cur_url = await web_login.web_login_manager.grab_google_cookies()
                            ready = web_login.has_aistudio_auth_cookies(cookies) and (
                                "aistudio.google.com" in cur_url.lower()
                            )
                            await ws.send_json(
                                {
                                    "type": "cookie_state",
                                    "ready": ready,
                                    "cookie_count": len(cookies),
                                    "url": cur_url,
                                }
                            )
                        except Exception:
                            pass

                tasks = [
                    asyncio.create_task(cdp_to_browser()),
                    asyncio.create_task(browser_to_cdp()),
                    asyncio.create_task(cookie_watcher()),
                ]
                done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for p_task in pending:
                    p_task.cancel()
        except WebSocketDisconnect:
            pass
        except Exception as exc:
            try:
                await ws.send_json({"type": "error", "message": str(exc)[:200]})
            except Exception:
                pass

    # ------------------------------------------------------------------ Ops & Migration Backup

    @router.get("/__zy/admin/ops/logs")
    async def admin_ops_logs(request: Request, component: str = "gateway", lines: int = 120) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        return {"component": component, "content": vps_monitor.tail_component_log(component, lines=lines)}

    @router.post("/__zy/admin/ops/restart")
    async def admin_ops_restart(request: Request) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        body = await request.json()
        ok, msg = vps_monitor.restart_systemd_service(str((body or {}).get("component") or ""))
        return JSONResponse({"ok": ok, "message": msg}, status_code=200 if ok else 400)

    @router.get("/__zy/admin/backup/export")
    async def admin_backup_export(request: Request) -> Response:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        data = backup_mgr.export_migration_tar_bytes(get_store())
        fname = f"egg-relay-zy-migration-{time.strftime('%Y%m%d-%H%M%S')}.tar.gz"
        return Response(
            content=data,
            media_type="application/gzip",
            headers={"Content-Disposition": f'attachment; filename="{fname}"'},
        )

    @router.post("/__zy/admin/backup/import")
    async def admin_backup_import(request: Request, file: UploadFile = File(...)) -> Any:
        deny = require_admin_api(request)
        if deny is not None:
            return deny
        raw = await file.read()
        try:
            res = backup_mgr.import_migration_tar_bytes(raw)
            return res
        except Exception as exc:
            return JSONResponse({"detail": str(exc)}, status_code=400)

    return router
