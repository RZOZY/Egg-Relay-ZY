"""OpenAI 兼容层端到端验证：/v1/chat/completions 与 /v1/models。"""

from __future__ import annotations

import json
import os
import time
import urllib.request

BASE = os.getenv("AISTUDIO_BASE_URL", "http://127.0.0.1:8080")
KEY = os.getenv("AISTUDIO_API_KEY", "aistudio-api")
MODEL = os.getenv("AISTUDIO_VERIFY_MODEL", "gemini-3.6-flash")


def post(body: dict, timeout: int = 600) -> tuple[int, str]:
    req = urllib.request.Request(
        BASE + "/v1/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
        method="POST",
    )
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            print(f"    ({time.time() - started:.1f}s)", flush=True)
            return resp.status, raw
    except urllib.error.HTTPError as exc:
        body_text = exc.read().decode("utf-8", "replace")
        print(f"    ({time.time() - started:.1f}s) HTTP {exc.code}", flush=True)
        return exc.code, body_text


results: list[bool] = []


def check(name: str, ok: bool, detail: str) -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}", flush=True)
    results.append(ok)


print("--- 1) 非流式基础对话 ---", flush=True)
status, raw = post(
    {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是一个简洁的中文助手。"},
            {"role": "user", "content": "用两句话介绍杭州西湖。"},
        ],
    }
)
data = json.loads(raw)
choice = (data.get("choices") or [{}])[0]
content = (choice.get("message") or {}).get("content") or ""
check(
    "non-stream",
    status == 200 and len(content) > 20 and choice.get("finish_reason") == "stop",
    f"ok len={len(content)} finish={choice.get('finish_reason')} usage={data.get('usage')}",
)

print("\n--- 2) 流式对话（SSE 分片）---", flush=True)
req = urllib.request.Request(
    BASE + "/v1/chat/completions",
    data=json.dumps(
        {
            "model": MODEL,
            "stream": True,
            "messages": [{"role": "user", "content": "用三句话介绍黄山。"}],
        },
        ensure_ascii=False,
    ).encode(),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)
chunks = 0
text = ""
done = False
started = time.time()
with urllib.request.urlopen(req, timeout=600) as resp:
    for line in resp:
        line = line.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            done = True
            break
        try:
            obj = json.loads(payload)
        except ValueError:
            continue
        chunks += 1
        for ch in obj.get("choices") or []:
            delta = ch.get("delta") or {}
            if isinstance(delta.get("content"), str):
                text += delta["content"]
print(f"    ({time.time() - started:.1f}s)", flush=True)
check("stream", done and chunks > 1 and len(text) > 20, f"chunks={chunks} len={len(text)} done={done}")

print("\n--- 3) 自定义工具调用（OpenAI tools）---", flush=True)
status, raw = post(
    {
        "model": MODEL,
        "messages": [{"role": "user", "content": "杭州现在天气怎么样？请调用工具。"}],
        "tools": [
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "查询城市实时天气",
                    "parameters": {
                        "type": "object",
                        "properties": {"city": {"type": "string"}},
                        "required": ["city"],
                    },
                },
            }
        ],
        "tool_choice": "auto",
    }
)
data = json.loads(raw)
message = ((data.get("choices") or [{}])[0].get("message") or {})
calls = message.get("tool_calls") or []
check(
    "tool call",
    bool(calls) and calls[0]["function"]["name"] == "get_weather",
    f"calls={[(c['id'], c['function']['name'], c['function']['arguments']) for c in calls]}",
)

print("\n--- 4) 工具结果回填（签名缓存）---", flush=True)
if calls:
    assistant_msg = {
        "role": "assistant",
        "content": message.get("content"),
        "tool_calls": calls,
    }
    status, raw = post(
        {
            "model": MODEL,
            "messages": [
                {"role": "user", "content": "杭州现在天气怎么样？请调用工具。"},
                assistant_msg,
                {
                    "role": "tool",
                    "tool_call_id": calls[0]["id"],
                    "content": json.dumps({"temp": "22C", "sky": "多云"}, ensure_ascii=False),
                },
            ],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "description": "查询城市实时天气",
                        "parameters": {
                            "type": "object",
                            "properties": {"city": {"type": "string"}},
                            "required": ["city"],
                        },
                    },
                }
            ],
        }
    )
    data = json.loads(raw)
    text2 = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    check("tool round trip", status == 200 and bool(text2), f"status={status} text={text2[:60]!r}")
else:
    check("tool round trip", False, "上一步没有产生 tool_calls")

print("\n--- 5) SillyTavern 风格杂项参数 ---", flush=True)
status, raw = post(
    {
        "model": MODEL,
        "messages": [{"role": "user", "content": "回一个字：好"}],
        "temperature": 1.1,
        "top_p": 0.95,
        "frequency_penalty": 0.2,
        "presence_penalty": 0.1,
        "max_tokens": 512,
        "stop": ["\n\nUser:"],
        "n": 1,
        "stream": False,
        "user": "sillytavern",
        "chat_completion_source": "custom",
    }
)
data = json.loads(raw)
content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
check("st-style extras", status == 200 and bool(content), f"status={status} text={content[:40]!r}")

print("\n--- 6) 流式 + 工具 ---", flush=True)
req = urllib.request.Request(
    BASE + "/v1/chat/completions",
    data=json.dumps(
        {
            "model": MODEL,
            "stream": True,
            "messages": [{"role": "user", "content": "查一下北京天气。"}],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "get_weather",
                        "description": "查询城市实时天气",
                        "parameters": {
                            "type": "object",
                            "properties": {"city": {"type": "string"}},
                            "required": ["city"],
                        },
                    },
                }
            ],
        },
        ensure_ascii=False,
    ).encode(),
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"},
    method="POST",
)
seen_tools = []
finish = None
with urllib.request.urlopen(req, timeout=600) as resp:
    for line in resp:
        line = line.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        try:
            obj = json.loads(payload)
        except ValueError:
            continue
        for ch in obj.get("choices") or []:
            if ch.get("finish_reason"):
                finish = ch["finish_reason"]
            for tc in (ch.get("delta") or {}).get("tool_calls") or []:
                seen_tools.append(tc["function"]["name"])
check("stream tool call", bool(seen_tools), f"tools={seen_tools} finish={finish}")

print(f"\n===== {sum(results)}/{len(results)} PASS =====", flush=True)
