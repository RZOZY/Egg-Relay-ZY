"""Unit tests for automatic pruning of unusable and duplicate accounts."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from aistudio_api.api import app as app_module
from aistudio_api.api import routes_accounts
from aistudio_api.api.routes_accounts import ProbeAndImportRequest, probe_and_import
from aistudio_api.api.state import runtime_state
from aistudio_api.application import api_service_gemini as gemini
from aistudio_api.application.account_orchestrator import (
    purge_existing_unusable_accounts,
    purge_unusable_account,
)
from aistudio_api.application.account_rotator import AccountRotator
from aistudio_api.application.account_service import AccountService
from aistudio_api.domain.errors import SessionExpiredError
from aistudio_api.infrastructure.account.account_store import AccountStore
from aistudio_api.infrastructure.gateway.session import GatewaySession, SessionContext


def _cookies_state(sid: str) -> dict[str, object]:
    return {
        "cookies": [
            {"name": "SID", "value": sid},
            {"name": "SAPISID", "value": f"sap-{sid}"},
        ]
    }


def test_save_account_deduplicates_by_email_across_auth_user_shift(tmp_path):
    store = AccountStore(accounts_dir=tmp_path / "accounts")
    first = store.save_account(
        name="Google Account (u/0)",
        email="User@Example.com",
        storage_state=_cookies_state("sid-old"),
        auth_user="0",
        cookie_id="cookie_old",
        tier="Pro",
        group="vip",
        notes="keep-me",
    )
    updated = store.save_account(
        name="Google Account (u/1)",
        email="user@example.com",
        storage_state=_cookies_state("sid-new"),
        auth_user="1",
        cookie_id="cookie_new",
        tier="Free",
    )

    assert updated.id == first.id
    assert updated.auth_user == "1"
    assert updated.cookie_id == "cookie_new"
    assert updated.tier == "Pro"
    assert updated.group == "vip"
    assert updated.notes == "keep-me"
    assert len(store.list_accounts()) == 1


@pytest.mark.asyncio
async def test_purge_existing_unusable_accounts_cleans_expired_empty_and_duplicates(
    tmp_path,
):
    store = AccountStore(accounts_dir=tmp_path / "accounts")
    service = AccountService(store)

    expired_acc = service.save_account_from_cookies(
        name="Expired",
        email="dead@example.test",
        storage_state=_cookies_state("sid-dead"),
        auth_user="0",
        cookie_id="c1",
    )
    empty_acc = service.save_account_from_cookies(
        name="Empty",
        email="empty@example.test",
        storage_state={"cookies": []},
        auth_user="1",
        cookie_id="c1",
    )
    dup_old = store.save_account(
        name="Dup Old",
        email="dup1@example.test",
        storage_state=_cookies_state("sid-dup1"),
        auth_user="2",
        cookie_id="c1",
    )
    # Force an old duplicate record sharing the same email as dup_old.
    dup_new = store.save_account(
        name="Dup New",
        email="dup1@example.test",
        storage_state=_cookies_state("sid-dup2"),
        account_id="acc_dup_newer",
        auth_user="0",
        cookie_id="c2",
    )
    healthy_acc = service.save_account_from_cookies(
        name="Healthy",
        email="healthy@example.test",
        storage_state=_cookies_state("sid-ok"),
        auth_user="3",
        cookie_id="c2",
    )
    disabled_acc = service.save_account_from_cookies(
        name="Disabled",
        email="disabled@example.test",
        storage_state=_cookies_state("sid-disabled"),
        auth_user="4",
        cookie_id="c2",
        enabled=False,
    )

    rotator = AccountRotator(store)
    rotator.record_session_expired(expired_acc.id, model="gemini-3.8-flash")
    rotator._model_pool["gemini-3.8-flash"] = [expired_acc.id, healthy_acc.id]
    rotator._model_cursor["gemini-3.8-flash"] = expired_acc.id
    rotator._model_cursor["gemini-legacy"] = "acc_ghost_cursor_only"
    assert "acc_ghost_cursor_only" in rotator.cleanup_ghost_accounts()
    assert rotator.get_model_cursor("gemini-legacy") is None

    service.set_active_account(expired_acc.id)
    session = GatewaySession()
    await service.activate_account(expired_acc.id, session)
    client = SimpleNamespace(session=session)

    deleted_ids = await purge_existing_unusable_accounts(
        probe_sessions=False,
        account_service=service,
        rotator=rotator,
        client=client,
    )

    assert set(deleted_ids) == {expired_acc.id, empty_acc.id, dup_old.id}
    remaining_ids = {a.id for a in service.list_accounts()}
    assert remaining_ids == {dup_new.id, healthy_acc.id, disabled_acc.id}
    assert rotator.get_model_cursor("gemini-3.8-flash") == healthy_acc.id
    assert expired_acc.id not in rotator._model_pool["gemini-3.8-flash"]
    assert not (tmp_path / "accounts" / expired_acc.id).exists()
    active_now = service.get_active_account()
    assert active_now is not None and active_now.id in {dup_new.id, healthy_acc.id}


@pytest.mark.asyncio
async def test_purge_unusable_account_respects_cookie_generation_guard(tmp_path):
    store = AccountStore(accounts_dir=tmp_path / "accounts")
    service = AccountService(store)
    acc = service.save_account_from_cookies(
        name="Gen",
        email="gen@example.test",
        storage_state=_cookies_state("sid-new"),
        cookie_id="cookie_new",
    )
    rotator = AccountRotator(store)

    purged = await purge_unusable_account(
        acc.id,
        reason="session_expired",
        expected_cookie_id="cookie_old",
        account_service=service,
        rotator=rotator,
        client=None,
    )
    assert purged is False
    assert service.get_account(acc.id) is not None


@pytest.mark.asyncio
async def test_runtime_session_expired_auto_deletes_account(tmp_path, monkeypatch):
    store = AccountStore(accounts_dir=tmp_path / "accounts")
    service = AccountService(store)
    dead = service.save_account_from_cookies(
        name="Dead",
        email="dead@example.test",
        storage_state=_cookies_state("sid-dead"),
        cookie_id="c_dead",
    )
    backup = service.save_account_from_cookies(
        name="Backup",
        email="backup@example.test",
        storage_state=_cookies_state("sid-ok"),
        cookie_id="c_ok",
    )
    rotator = AccountRotator(store)
    session = GatewaySession()
    await service.activate_account(dead.id, session)
    client = SimpleNamespace(session=session)
    ctx = SessionContext(
        auth_file=str(service.get_account_auth_path(dead.id)),
        auth_user="0",
        cookies={"SID": "sid-dead"},
        cookie_id="c_dead",
    )

    orig_svc = runtime_state.account_service
    orig_rot = runtime_state.rotator
    orig_cli = runtime_state.client
    try:
        monkeypatch.setattr(runtime_state, "account_service", service)
        monkeypatch.setattr(runtime_state, "rotator", rotator)
        monkeypatch.setattr(runtime_state, "client", client)
        monkeypatch.setattr(
            "aistudio_api.infrastructure.account.cookie_parser.probe_aistudio_session",
            AsyncMock(return_value=(False, "signed_out")),
        )
        monkeypatch.setattr(gemini, "MAX_RETRIES", 1)

        with pytest.raises(HTTPException) as err:
            await gemini.handle_attempt_exception(
                SessionExpiredError("expired"),
                attempt=0,
                model_path="gemini-3.8-flash",
                normalized_model="models/gemini-3.8-flash",
                request_ctx=ctx,
            )

        assert err.value.status_code == 401
        assert service.get_account(dead.id) is None
        assert service.get_account(backup.id) is not None
        assert service.get_active_account().id == backup.id
    finally:
        runtime_state.account_service = orig_svc
        runtime_state.rotator = orig_rot
        runtime_state.client = orig_cli


@pytest.mark.asyncio
async def test_probe_and_import_cleans_previously_expired_accounts(
    tmp_path, monkeypatch
):
    store = AccountStore(accounts_dir=tmp_path / "accounts")
    service = AccountService(store)
    old_dead = service.save_account_from_cookies(
        name="Dead",
        email="dead-gone@example.test",
        storage_state=_cookies_state("sid-gone"),
        auth_user="0",
        cookie_id="c_old",
    )
    rotator = AccountRotator(store)
    rotator.record_session_expired(old_dead.id)
    runtime = SimpleNamespace(client=SimpleNamespace(session=None), rotator=rotator)

    monkeypatch.setattr(
        "aistudio_api.infrastructure.account.cookie_parser.probe_google_accounts_infinite",
        AsyncMock(
            return_value=[
                {
                    "auth_user": "0",
                    "email": "fresh@example.test",
                    "tier": "Pro",
                }
            ]
        ),
    )

    resp = await probe_and_import(
        ProbeAndImportRequest(cookies="SID=sid-fresh; SAPISID=sap-fresh"),
        account_service=service,
        runtime_state=runtime,
    )
    assert resp.imported_count == 1
    assert service.get_account(old_dead.id) is None
    assert [a.email for a in service.list_accounts()] == ["fresh@example.test"]


@pytest.mark.asyncio
async def test_background_probe_signed_out_deletes_unusable_account(
    tmp_path, monkeypatch
):
    from aistudio_api.application import account_rotator, account_service
    from aistudio_api.infrastructure.account import account_store, cookie_parser
    from aistudio_api.infrastructure.waa import daemon

    store = AccountStore(accounts_dir=tmp_path / "accounts")
    service = AccountService(store)
    dead = service.save_account_from_cookies(
        name="DeadBG",
        email="deadbg@example.test",
        storage_state=_cookies_state("sid-deadbg"),
        cookie_id="c_bg",
    )
    rotator = AccountRotator(store)
    session = GatewaySession()
    client = SimpleNamespace(session=session, switch_auth=AsyncMock(), close=AsyncMock())
    monkeypatch.setattr(
        service,
        "rotate_account_cookies",
        AsyncMock(return_value={"ok": False, "status": 401, "cookies": _cookies_state("sid-deadbg")}),
    )
    cycle_finished = asyncio.Event()
    stay_idle = asyncio.Event()
    tasks: list[asyncio.Task[object]] = []
    original_create_task = asyncio.create_task

    async def controlled_sleep(delay):
        if delay == 5.0:
            return
        cycle_finished.set()
        await stay_idle.wait()

    def capture_task(coro):
        t = original_create_task(coro)
        tasks.append(t)
        return t

    monkeypatch.setattr(daemon, "ensure_signer_ready", AsyncMock())
    monkeypatch.setattr(daemon, "stop_signer_daemon", AsyncMock())
    monkeypatch.setattr(account_store, "AccountStore", lambda: store)
    monkeypatch.setattr(account_service, "AccountService", lambda _s: service)
    monkeypatch.setattr(account_rotator, "init_rotator", lambda _s: rotator)
    monkeypatch.setattr(app_module, "AIStudioClient", lambda: client)
    monkeypatch.setattr(
        cookie_parser,
        "probe_aistudio_session",
        AsyncMock(return_value=(False, "signed_out")),
    )
    monkeypatch.setattr(
        app_module,
        "asyncio",
        SimpleNamespace(
            sleep=controlled_sleep,
            create_task=capture_task,
            Semaphore=asyncio.Semaphore,
            gather=asyncio.gather,
            CancelledError=asyncio.CancelledError,
        ),
    )

    try:
        async with app_module.lifespan(app_module.app):
            await asyncio.wait_for(cycle_finished.wait(), timeout=2.0)
            assert service.get_account(dead.id) is None
    finally:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
