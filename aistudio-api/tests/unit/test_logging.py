"""Comprehensive unit tests for unified logging and request dump subsystem."""

from __future__ import annotations

import io
import logging
import os
from unittest.mock import patch

import httpx
import pytest

from aistudio_api.api.app import app
from aistudio_api.infrastructure.utils.logger import (
    UnifiedFormatter,
    dump_request_exchange,
    get_log_level,
    get_logger,
    is_debug_env_active,
    is_dump_requests_enabled,
    set_dump_requests,
    set_log_level,
    setup_logging,
)


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    )


def test_unified_formatter_plain_and_colored():
    plain_formatter = UnifiedFormatter(use_color=False)
    color_formatter = UnifiedFormatter(use_color=True)

    record = logging.LogRecord(
        name="aistudio.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="这是一条中文测试日志",
        args=(),
        exc_info=None,
    )

    plain_output = plain_formatter.format(record)
    assert "[INFO]" in plain_output
    assert "[aistudio.test]" in plain_output
    assert "这是一条中文测试日志" in plain_output

    color_output = color_formatter.format(record)
    assert "\033[32m" in color_output  # Green color code for INFO
    assert "这是一条中文测试日志" in color_output


def test_logger_namespace_hierarchy():
    logger1 = get_logger("server")
    assert logger1.name == "aistudio.server"

    logger2 = get_logger("aistudio.gateway")
    assert logger2.name == "aistudio.gateway"

    logger3 = get_logger("aistudio")
    assert logger3.name == "aistudio"


def test_dynamic_log_level_switching():
    setup_logging("INFO")
    assert get_log_level() == "INFO"
    assert logging.getLogger("aistudio").level == logging.INFO

    set_log_level("DEBUG")
    assert get_log_level() == "DEBUG"
    assert logging.getLogger("aistudio").level == logging.DEBUG

    set_log_level("WARNING")
    assert get_log_level() == "WARNING"
    assert logging.getLogger("aistudio").level == logging.WARNING

    set_log_level(logging.ERROR)
    assert get_log_level() == "ERROR"
    assert logging.getLogger("aistudio").level == logging.ERROR

    # 恢复默认
    set_log_level("INFO")


def test_debug_env_var_triggers_dump_without_changing_log_level():
    """验证 DEBUG 环境变量仅用于触发 dump 请求，绝不影响日志输出级别。"""
    set_log_level("INFO")
    initial_level = get_log_level()

    # 1. 模拟 DEBUG="1"
    with patch.dict(os.environ, {"DEBUG": "1"}, clear=False):
        assert is_debug_env_active() is True
        assert is_dump_requests_enabled() is True
        # 严格断言：日志级别绝不能被 DEBUG 环境变量修改为 DEBUG！
        assert get_log_level() == initial_level
        assert get_log_level() == "INFO"

    # 2. 模拟 DEBUG="true"
    with patch.dict(os.environ, {"DEBUG": "true"}, clear=False):
        assert is_debug_env_active() is True
        assert is_dump_requests_enabled() is True
        assert get_log_level() == "INFO"

    # 3. 模拟 DEBUG="dump"
    with patch.dict(os.environ, {"DEBUG": "dump"}, clear=False):
        assert is_debug_env_active() is True
        assert is_dump_requests_enabled() is True
        assert get_log_level() == "INFO"

    # 4. 模拟未设置 DEBUG 且未设置其他环境变量
    env_clean = dict(os.environ)
    env_clean.pop("DEBUG", None)
    env_clean.pop("AISTUDIO_DEBUG", None)
    env_clean.pop("AISTUDIO_DUMP_REQUESTS", None)
    with patch.dict(os.environ, env_clean, clear=True):
        set_dump_requests(False)
        assert is_debug_env_active() is False
        assert is_dump_requests_enabled() is False
        assert get_log_level() == "INFO"


def test_dump_request_exchange_output():
    """验证请求详细转储报文格式与中文标识。"""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(UnifiedFormatter(use_color=False))
    dump_lgr = get_logger("dump")
    dump_lgr.addHandler(handler)
    dump_lgr.setLevel(logging.INFO)

    try:
        dump_request_exchange(
            req_id="req_test123",
            method="POST",
            url="/v1beta/models/gemini-3.7-flash:generateContent",
            client="127.0.0.1:54321",
            headers={
                "authorization": "Bearer secret1234567890",
                "user-agent": "test-client",
            },
            query_params={"key": "xyz"},
            body_text='{"contents": [{"role": "user", "parts": [{"text": "你好"}]}]}',
            status_code=200,
            elapsed_ms=123.45,
            response_headers={"content-type": "application/json"},
            response_text='{"candidates": [{"content": {"parts": [{"text": "你好！有什么我可以帮你的？"}]}}]}',
            is_stream=False,
        )
        output = stream.getvalue()

        assert (
            "==================== [请求报文转储: req_test123] ===================="
            in output
        )
        assert "客户端:       127.0.0.1:54321" in output
        assert (
            "请求接口:     POST /v1beta/models/gemini-3.7-flash:generateContent"
            in output
        )
        assert "Bearer secre..." in output  # 敏感 Token 适度脱敏
        assert "你好" in output
        assert (
            "-------------------- [响应报文转储: req_test123] --------------------"
            in output
        )
        assert "响应状态:     HTTP 200" in output
        assert "处理耗时:     123.45 ms" in output
        assert "你好！有什么我可以帮你的？" in output
        assert (
            "==================== [转储结束: req_test123] ===================="
            in output
        )
    finally:
        dump_lgr.removeHandler(handler)


@pytest.mark.asyncio
async def test_get_config_includes_logging_fields():
    """验证 GET /config 包含 log_level, dump_requests, debug_env_active 字段。"""
    async with _client() as client:
        resp = await client.get("/config")
        assert resp.status_code == 200
        data = resp.json()
        assert "log_level" in data
        assert "dump_requests" in data
        assert "debug_env_active" in data
        assert isinstance(data["dump_requests"], bool)
        assert isinstance(data["debug_env_active"], bool)


@pytest.mark.asyncio
async def test_update_logging_config_endpoint(tmp_path):
    """验证 PUT /config/logging 能即时更新并持久化配置。"""
    test_yaml = tmp_path / "config.yaml"
    test_yaml.write_text("api_keys: []\n", encoding="utf-8")

    with patch(
        "aistudio_api.infrastructure.gateway.model_defaults._resolve_config_path",
        return_value=test_yaml,
    ):
        async with _client() as client:
            resp = await client.put(
                "/config/logging",
                json={"level": "WARNING", "dump_requests": True},
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["ok"] is True
            assert data["log_level"] == "WARNING"
            assert data["dump_requests"] is True

            # 验证运行时已被即时修改
            assert get_log_level() == "WARNING"
            assert is_dump_requests_enabled() is True

            # 验证持久化到了 YAML
            saved_content = test_yaml.read_text(encoding="utf-8")
            assert "logging:" in saved_content
            assert "level: WARNING" in saved_content
            assert "dump_requests: true" in saved_content

            # 恢复设置
            await client.put(
                "/config/logging", json={"level": "INFO", "dump_requests": False}
            )
            assert get_log_level() == "INFO"


@pytest.mark.asyncio
async def test_middleware_request_dump_and_access_log():
    """验证中间件在 dump_requests=True 时正确拦截并完整响应。"""
    set_dump_requests(True)
    try:
        async with _client() as client:
            resp = await client.get("/health")
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "ok"
    finally:
        set_dump_requests(False)


def test_dump_request_to_file_by_req_id(tmp_path):
    """验证按照请求 ID 转储为独立 JSON 文件并携带所有必要完整信息。"""
    from aistudio_api.infrastructure.utils.logger import (
        get_dump_dir,
        is_dump_to_file_enabled,
        set_dump_dir,
        set_dump_to_file,
    )

    dump_test_dir = tmp_path / "test_dumps"
    set_dump_dir(dump_test_dir)
    set_dump_to_file(True)

    try:
        assert is_dump_to_file_enabled() is True
        assert get_dump_dir() == dump_test_dir

        test_req_id = "req_f96e327d"
        dump_request_exchange(
            req_id=test_req_id,
            method="POST",
            url="/v1beta/models/gemini-2.5-flash:generateContent",
            client="127.0.0.1:45678",
            headers={
                "content-type": "application/json",
                "x-goog-api-key": "secret_key",
            },
            query_params={"alt": "sse"},
            body_text='{"contents": [{"role": "user", "parts": [{"text": "测试抗截断"}]}], "tools": [{"functionDeclarations": [{"name": "reply_fn"}]}]}',
            status_code=200,
            elapsed_ms=88.5,
            response_headers={"content-type": "application/json"},
            response_text='{"candidates": [{"content": {"parts": [{"text": "成功"}]}}]}',
            is_stream=False,
        )

        target_dump_file = dump_test_dir / f"{test_req_id}.json"
        latest_dump_file = dump_test_dir / "latest_request.json"

        assert target_dump_file.exists()
        assert latest_dump_file.exists()

        import json

        data = json.loads(target_dump_file.read_text(encoding="utf-8"))
        assert data["req_id"] == test_req_id
        assert data["method"] == "POST"
        assert data["url"] == "/v1beta/models/gemini-2.5-flash:generateContent"
        assert data["client"] == "127.0.0.1:45678"
        assert data["headers"]["content-type"] == "application/json"
        assert data["query_params"]["alt"] == "sse"
        assert data["status_code"] == 200
        assert data["elapsed_ms"] == 88.5
        assert data["is_stream"] is False
        assert data["body"]["tools"][0]["functionDeclarations"][0]["name"] == "reply_fn"
        assert "测试抗截断" in data["raw_body"]
        assert (
            data["response_body"]["candidates"][0]["content"]["parts"][0]["text"]
            == "成功"
        )
    finally:
        set_dump_to_file(None)
        set_dump_dir(None)


def test_set_dump_to_file_overrides_env_var():
    """Verify set_dump_to_file(False) overrides AISTUDIO_DUMP_FILE env var via module global."""
    from aistudio_api.infrastructure.utils.logger import (
        is_dump_to_file_enabled,
        set_dump_to_file,
    )

    with patch.dict(os.environ, {"AISTUDIO_DUMP_FILE": "1"}, clear=False):
        set_dump_to_file(False)
        try:
            assert is_dump_to_file_enabled() is False
        finally:
            set_dump_to_file(None)


@pytest.mark.asyncio
async def test_file_only_dump_without_console_dump_works_for_keepalive_stream(tmp_path):
    """Verify dump_to_file=True works when dump_requests=False and does not buffer streaming responses."""
    import json

    from fastapi.responses import StreamingResponse

    from aistudio_api.infrastructure.utils.logger import (
        set_dump_dir,
        set_dump_requests,
        set_dump_to_file,
    )

    dump_dir = tmp_path / "file_only_dumps"
    set_dump_dir(dump_dir)
    set_dump_requests(False)
    set_dump_to_file(True)

    @app.get("/_test_keepalive_dump")
    async def _test_keepalive_route():
        async def _gen():
            yield b"\n"
            yield b'{"ok":true}'

        return StreamingResponse(
            _gen(),
            media_type="application/json",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    try:
        async with _client() as client:
            resp = await client.get("/_test_keepalive_dump")
            assert resp.status_code == 200
            assert resp.content == b'\n{"ok":true}'

        latest = dump_dir / "latest_request.json"
        assert latest.is_file()
        payload = json.loads(latest.read_text(encoding="utf-8"))
        assert payload["raw_response_body"] == '\n{"ok":true}'
        assert payload["status_code"] == 200
    finally:
        app.router.routes[:] = [
            r
            for r in app.router.routes
            if getattr(r, "path", None) != "/_test_keepalive_dump"
        ]
        set_dump_to_file(None)
        set_dump_requests(None)
        set_dump_dir(None)


def test_request_log_filters_non_generation_entries(tmp_path, monkeypatch):
    """请求明细在加载和判断时应过滤 /v1/models、OPTIONS、:countTokens 等非生成测试请求。"""
    import json

    from aistudio_api.application import request_log

    log_file = tmp_path / "requests.json"
    log_file.write_text(
        json.dumps(
            {
                "seq": 5,
                "entries": [
                    {
                        "id": 1,
                        "method": "GET",
                        "path": "/v1/models",
                        "model": "-",
                        "status": 200,
                        "ok": False,
                        "duration_ms": 12.0,
                    },
                    {
                        "id": 2,
                        "method": "OPTIONS",
                        "path": "/v1/chat/completions",
                        "model": "-",
                        "status": 200,
                        "ok": False,
                        "duration_ms": 1.0,
                    },
                    {
                        "id": 3,
                        "method": "GET",
                        "path": "/v1beta/models",
                        "model": "-",
                        "status": 200,
                        "ok": False,
                        "duration_ms": 5.0,
                    },
                    {
                        "id": 4,
                        "method": "POST",
                        "path": "/v1beta/models/gemini-4-hydrogen:countTokens",
                        "model": "gemini-4-hydrogen",
                        "status": 200,
                        "ok": True,
                        "duration_ms": 20.0,
                    },
                    {
                        "id": 5,
                        "method": "POST",
                        "path": "/v1/chat/completions",
                        "model": "gemini-4-hydrogen",
                        "status": 200,
                        "ok": True,
                        "duration_ms": 500.0,
                        "content_chars": 42,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("AISTUDIO_REQUEST_LOG_FILE", str(log_file))
    monkeypatch.setenv("AISTUDIO_REQUEST_LOG_PERSIST", "1")
    monkeypatch.setattr(request_log, "_loaded", False)
    with request_log._lock:
        old_entries = list(request_log._entries)
        old_seq = request_log._seq
        request_log._entries.clear()

    try:
        count = request_log.load()
        assert count == 1
        loaded = request_log.list_entries()
        assert [e["id"] for e in loaded] == [5]
        persisted = json.loads(log_file.read_text(encoding="utf-8"))
        assert [e["id"] for e in persisted["entries"]] == [5]
    finally:
        with request_log._lock:
            request_log._entries.clear()
            request_log._entries.extend(old_entries)
            request_log._seq = old_seq
        monkeypatch.setattr(request_log, "_loaded", True)


@pytest.mark.asyncio
async def test_middleware_skips_models_and_options_in_request_log(monkeypatch):
    """GET /v1/models 与 OPTIONS /v1/chat/completions 不应写入请求明细。"""
    from aistudio_api.application import request_log

    recorded: list[tuple[str, str]] = []
    monkeypatch.setattr(
        request_log,
        "record",
        lambda **kwargs: recorded.append((kwargs["method"], kwargs["path"])) or 1,
    )

    async with _client() as client:
        r_opt = await client.options("/v1/chat/completions")
        assert r_opt.status_code in (200, 405)
        r_models = await client.get("/v1/models")
        assert r_models.status_code in (200, 401)

    assert recorded == []


def test_request_log_default_limit_1000_and_16_cutoff_cycles(tmp_path, monkeypatch):
    """验证默认上限为 1000 且按每天下午四点（16:00）划分日期周期。"""
    from datetime import datetime

    from aistudio_api.application import request_log

    log_file = tmp_path / "requests_1000.json"
    monkeypatch.delenv("AISTUDIO_REQUEST_LOG_MAX", raising=False)
    monkeypatch.setenv("AISTUDIO_QUOTA_RESET_HOUR", "16")
    monkeypatch.setenv("AISTUDIO_REQUEST_LOG_FILE", str(log_file))
    monkeypatch.setenv("AISTUDIO_REQUEST_LOG_PERSIST", "0")

    assert request_log.DEFAULT_MAX_ENTRIES == 1000
    assert request_log.max_entries() == 1000

    dt_before = datetime(2026, 12, 12, 15, 59, 59).astimezone()
    dt_after = datetime(2026, 12, 12, 16, 0, 0).astimezone()
    assert request_log.cycle_key_for_ts(dt_before.timestamp()) == "2026-12-11"
    assert request_log.cycle_key_for_ts(dt_after.timestamp()) == "2026-12-12"

    with request_log._lock:
        old_entries = list(request_log._entries)
        old_seq = request_log._seq
        request_log._entries.clear()
        request_log._ensure_capacity()
        for i in range(450):
            ts = dt_before.timestamp() if i < 200 else dt_after.timestamp()
            request_log._seq += 1
            request_log._entries.append(
                {
                    "id": request_log._seq,
                    "ts": ts,
                    "time": request_log._now_iso(ts),
                    "method": "POST",
                    "path": "/v1/chat/completions",
                    "model": "gemini-3.8-flash",
                    "status": 200,
                    "ok": True,
                    "duration_ms": 100.0,
                    "account": "-",
                    "tier": "-",
                    "stream": False,
                    "channel": "OpenAI",
                }
            )

    try:
        st = request_log.stats()
        assert st["capacity"] == 1000
        assert st["total"] == 450
        assert st["cycle_reset_hour"] == 16
        assert {c["key"]: c["total"] for c in st["cycles"]} == {
            "2026-12-12": 250,
            "2026-12-11": 200,
        }
        assert len(request_log.list_entries(limit=1000)) == 450
        assert len(request_log.list_entries(limit=1000, cycle="2026-12-11")) == 200
        assert len(request_log.list_entries(limit=1000, cycle="2026-12-12")) == 250
    finally:
        with request_log._lock:
            request_log._entries.clear()
            request_log._entries.extend(old_entries)
            request_log._seq = old_seq


@pytest.mark.asyncio
async def test_api_requests_endpoint_honors_1000_limit_and_cycle_filter(monkeypatch):
    """验证 GET /api/requests 支持超过 300 条返回并支持按 16:00 周期筛选。"""
    from datetime import datetime

    from aistudio_api.application import request_log
    from aistudio_api.config import settings

    monkeypatch.setattr(settings, "web_password", "")
    monkeypatch.delenv("AISTUDIO_REQUEST_LOG_MAX", raising=False)
    monkeypatch.setenv("AISTUDIO_QUOTA_RESET_HOUR", "16")

    dt1 = datetime(2026, 12, 11, 16, 10, 0).astimezone().timestamp()
    dt2 = datetime(2026, 12, 12, 16, 10, 0).astimezone().timestamp()

    with request_log._lock:
        old_entries = list(request_log._entries)
        old_seq = request_log._seq
        request_log._entries.clear()
        request_log._ensure_capacity()
        for i in range(350):
            ts = dt1 if i < 50 else dt2
            request_log._seq += 1
            request_log._entries.append(
                {
                    "id": request_log._seq,
                    "ts": ts,
                    "time": request_log._now_iso(ts),
                    "method": "POST",
                    "path": "/v1/chat/completions",
                    "model": "gemini-3.8-flash",
                    "status": 200,
                    "ok": True,
                    "duration_ms": 50.0,
                    "account": "-",
                    "tier": "-",
                    "stream": False,
                    "channel": "OpenAI",
                }
            )

    try:
        async with _client() as client:
            resp_all = await client.get("/api/requests?limit=1000")
            assert resp_all.status_code == 200
            data_all = resp_all.json()
            assert len(data_all["entries"]) == 350
            assert data_all["stats"]["capacity"] == 1000

            resp_cycle = await client.get("/api/requests?limit=1000&cycle=2026-12-11")
            assert resp_cycle.status_code == 200
            assert len(resp_cycle.json()["entries"]) == 50
    finally:
        with request_log._lock:
            request_log._entries.clear()
            request_log._entries.extend(old_entries)
            request_log._seq = old_seq
