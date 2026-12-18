"""Tests for Discord OAuth2 community verification, SillyTavern portal, Mihomo config hardening, and migration archive."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

_GATEWAY_DIR = Path(__file__).resolve().parents[2]
if str(_GATEWAY_DIR) not in sys.path:
    sys.path.insert(0, str(_GATEWAY_DIR))

from gateway import gateway as gw  # noqa: E402
from gateway.zy import backup_mgr, db as zy_db, discord_auth, mihomo_mgr, vps_monitor  # noqa: E402


class _FakeDiscordHttpClient:
    def __init__(self, guilds: list[dict[str, str]]) -> None:
        self.guilds = guilds

    async def post(self, url: str, **kwargs) -> httpx.Response:
        return httpx.Response(
            200,
            json={"access_token": "tok_abc", "token_type": "Bearer"},
            request=httpx.Request("POST", url),
        )

    async def get(self, url: str, **kwargs) -> httpx.Response:
        if url.endswith("/users/@me"):
            return httpx.Response(
                200,
                json={"id": "777888", "username": "egg_fan", "global_name": "发蛋群友"},
                request=httpx.Request("GET", url),
            )
        if url.endswith("/users/@me/guilds"):
            return httpx.Response(
                200,
                json=self.guilds,
                request=httpx.Request("GET", url),
            )
        return httpx.Response(404, request=httpx.Request("GET", url))


def test_discord_oauth_guild_member_pass_and_reject(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("EGG_DATA_DIR", str(tmp_path / "data"))
    store = zy_db.reset_store_for_test(tmp_path / "data" / "gateway" / "egg_relay.db")
    store.set_settings(
        {
            "discord_client_id": "cid_123",
            "discord_client_secret": "csec_456",
            "discord_allowed_guild_ids": "111222333",
            "discord_guild_name": "类脑服务器",
        }
    )

    # Not in target guild -> rejected
    fake_out = _FakeDiscordHttpClient(guilds=[{"id": "999999", "name": "Other"}])
    ok1, msg1, _, key1 = asyncio.run(
        discord_auth.complete_discord_oauth(
            client=fake_out,  # type: ignore[arg-type]
            store=store,
            code="code1",
            redirect_uri="https://egg.example.com/auth/discord/callback",
        )
    )
    assert ok1 is False and key1 is None and "类脑服务器" in msg1

    # In target guild -> approved & issued 1 personal sk-egg- key
    fake_in = _FakeDiscordHttpClient(guilds=[{"id": "111222333", "name": "类脑"}])
    ok2, _, user2, key2 = asyncio.run(
        discord_auth.complete_discord_oauth(
            client=fake_in,  # type: ignore[arg-type]
            store=store,
            code="code2",
            redirect_uri="https://egg.example.com/auth/discord/callback",
        )
    )
    assert ok2 is True and user2 is not None and key2 is not None
    assert key2["key_value"].startswith("sk-egg-")


def test_portal_sillytavern_only_and_mihomo_hardening_and_migration(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("EGG_DATA_DIR", str(tmp_path / "data"))
    store = zy_db.reset_store_for_test(tmp_path / "data" / "gateway" / "egg_relay.db")
    _, key_row = store.issue_or_get_discord_key(
        discord_id="555111", username="st_user", global_name="酒馆玩家", guild_id="111222333"
    )

    with TestClient(gw.app) as client:
        r_portal = client.get("/portal")
        assert r_portal.status_code == 200
        assert "SillyTavern" in r_portal.text
        assert "Cherry Studio" not in r_portal.text
        assert "ChatBox" not in r_portal.text

        r_st = client.get("/api/portal/status")
        assert r_st.status_code == 200
        body = r_st.json()
        assert [b["id"] for b in body["buckets"]] == ["4C", "4N", "4H", "3.1-Pro", "3.8-Flash", "Flash-Lite", "Image", "Gemma"]

        # Manual key lookup works on portal
        r_lk = client.post("/api/portal/lookup-key", json={"key": key_row["key_value"]})
        assert r_lk.status_code == 200 and r_lk.json()["ok"] is True

    # Mihomo Clash YAML sanitization MUST force bind-address=127.0.0.1 and allow-lan=False
    sample_clash = """
mixed-port: 9999
allow-lan: true
proxies:
  - name: "US-Clean-01"
    type: ss
    server: 1.2.3.4
    port: 443
    cipher: aes-128-gcm
    password: secret
  - name: "JP-Clean-02"
    type: vmess
    server: 5.6.7.8
    port: 443
    uuid: 00000000-0000-0000-0000-000000000000
    alterId: 0
    cipher: auto
"""
    safe_cfg, names = mihomo_mgr.build_safe_mihomo_config(sample_clash)
    assert safe_cfg["allow-lan"] is False
    assert safe_cfg["bind-address"] == "127.0.0.1"
    assert safe_cfg["external-controller"] == "127.0.0.1:9090"
    assert names == ["US-Clean-01", "JP-Clean-02"]

    # VPS telemetry returns valid metrics dict
    metrics = vps_monitor.get_vps_metrics()
    assert metrics["cpu_cores"] >= 1
    assert metrics["mem_total_mb"] > 0

    # Migration tar.gz round-trip export & import
    tar_bytes = backup_mgr.export_migration_tar_bytes(store)
    assert len(tar_bytes) > 200

    # Simulate migrating to a brand-new VPS data dir!
    new_data = tmp_path / "new_vps_data"
    monkeypatch.setenv("EGG_DATA_DIR", str(new_data))
    res = backup_mgr.import_migration_tar_bytes(tar_bytes)
    assert res["ok"] is True
    migrated_store = zy_db.ZyStore(new_data / "gateway" / "egg_relay.db")
    assert migrated_store.get_key_by_value(key_row["key_value"]) is not None
    assert migrated_store.get_discord_user("555111") is not None


def test_local_login_sync_token_and_bat_generation() -> None:
    from gateway.zy import local_login_script

    tok = local_login_script.issue_sync_token(ttl_seconds=600, name_prefix="MyPro")
    assert tok["token"].startswith("zysync_")
    bat = local_login_script.render_windows_bat(
        gateway_url="http://127.0.0.1:3001",
        sync_token=tok["token"],
        name_prefix="MyPro",
    )
    assert "-EncodedCommand" in bat
    assert local_login_script.consume_sync_token(tok["token"], burn=False) is not None
    assert local_login_script.consume_sync_token(tok["token"], burn=True) is not None
    assert local_login_script.consume_sync_token(tok["token"], burn=True) is None


def test_unified_pale_teal_theme_and_three_mode_switcher() -> None:
    import re
    from gateway.zy.admin_zy_ui import ADMIN_ZY_HTML
    from gateway.zy.portal_ui import PORTAL_HTML
    from gateway.zy.ui_theme import LOGIN_ZY_HTML

    for name, html_doc in (("portal", PORTAL_HTML), ("admin", ADMIN_ZY_HTML), ("login", LOGIN_ZY_HTML)):
        for tok in ("__THEME_", "__FAVICON_", "__BRAND_", "__SLEEPY_", "__GUARD_"):
            assert tok not in html_doc, f"Unreplaced placeholder {tok} in {name}"
        assert "雲妈小锅饭" in html_doc, f"Missing brand name in {name}"
        assert "data:image/svg+xml," in html_doc, f"Missing black cat SVG favicon in {name}"
        assert "cat-ear-fill" in html_doc, f"Missing black cat vector mascot in {name}"
        assert "--primary: #149688;" in html_doc
        assert "--primary: #63d8c8;" in html_doc
        modes = set(re.findall(r'data-theme-set="([^"]+)"', html_doc))
        assert modes == {"light", "dark", "system"}, f"{name} theme modes mismatch: {modes}"
        assert "浅色" in html_doc and "深色" in html_doc and "跟随系统" in html_doc

    # Verify split-brain /upstream/ links are eliminated from Admin UI and native upstreams CRUD is wired
    assert "/upstream/" not in ADMIN_ZY_HTML
    assert "上游原版高级页" not in ADMIN_ZY_HTML
    assert "/__zy/admin/upstreams" in ADMIN_ZY_HTML


def test_ssh_sso_single_use_ticket_login(tmp_path: Path, monkeypatch) -> None:
    import secrets as _sec
    import time as _time

    monkeypatch.setenv("EGG_DATA_DIR", str(tmp_path / "data"))
    zy_db.reset_store_for_test(tmp_path / "data" / "gateway" / "egg_relay.db")
    t_path = zy_db.default_db_path().parent / ".ssh_sso_ticket.json"
    ticket = _sec.token_urlsafe(32)
    t_path.write_text(json.dumps({"ticket": ticket, "exp": _time.time() + 45}), encoding="utf-8")

    with TestClient(gw.app) as client:
        # 1st use succeeds, sets gw_admin cookie, and redirects straight to /admin
        r1 = client.get(f"/__zy/admin/ssh-sso?t={ticket}", follow_redirects=False)
        assert r1.status_code == 302
        assert r1.headers["location"] == "/admin"
        assert "gw_admin=" in r1.headers.get("set-cookie", "")
        assert not t_path.exists()

        # Replay of the exact same ticket is rejected (burned on 1st read)
        r2 = client.get(f"/__zy/admin/ssh-sso?t={ticket}", follow_redirects=False)
        assert r2.status_code == 302
        assert r2.headers["location"] == "/login"


