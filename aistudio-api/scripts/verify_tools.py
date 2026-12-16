"""端到端验证：自定义工具调用 + 抗截断互不干扰。

对 127.0.0.1:8080 逐个场景发请求并打印判定结果。
"""

from __future__ import annotations

import json
import time
import urllib.request

BASE = "http://127.0.0.1:8080"
KEY = "aistudio-api"
MODEL = "gemini-3.8-flash"

WEATHER_TOOL = {
    "functionDeclarations": [
        {
            "name": "get_weather",
            "description": "查询城市实时天气",
            "parameters": {
                "type": "OBJECT",
                "properties": {"city": {"type": "STRING"}},
                "required": ["city"],
            },
        },
        {
            "name": "get_time",
            "description": "查询城市当前时间",
            "parameters": {
                "type": "OBJECT",
                "properties": {"city": {"type": "STRING"}},
                "required": ["city"],
            },
        },
    ]
}


def post(path: str, body: dict, timeout: int = 300) -> str:
    data = json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json", "x-goog-api-key": KEY},
        method="POST",
    )
    started = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
    print(f"    ({time.time() - started:.1f}s)", flush=True)
    return raw


def visible_text(payload: dict) -> str:
    out = []
    for cand in payload.get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            if part.get("text") and not part.get("thought"):
                out.append(part["text"])
    return "".join(out)


def tool_calls(payload: dict) -> list[dict]:
    calls = []
    for cand in payload.get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            if part.get("functionCall"):
                calls.append({**part["functionCall"], "_signature": part.get("thoughtSignature")})
    return calls


def report(name: str, ok: bool, detail: str) -> bool:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}", flush=True)
    return ok


results: list[bool] = []

# 1) AUTO：应真实调用 get_weather
print("\n--- 1) AUTO 模式调用自定义工具 ---", flush=True)
body = {
    "contents": [{"role": "user", "parts": [{"text": "杭州现在天气怎么样？请调用工具。"}]}],
    "tools": [WEATHER_TOOL],
    "toolConfig": {"functionCallingConfig": {"mode": "AUTO"}},
}
payload = json.loads(post(f"/v1beta/models/{MODEL}:generateContent", body))
calls = tool_calls(payload)
results.append(
    report(
        "AUTO tool call",
        bool(calls) and calls[0]["name"] == "get_weather",
        f"calls={calls}",
    )
)

# 2) 强制 ANY + allowedFunctionNames
print("\n--- 2) 强制 ANY 指定 get_time ---", flush=True)
body = {
    "contents": [{"role": "user", "parts": [{"text": "随便说点什么。"}]}],
    "tools": [WEATHER_TOOL],
    "toolConfig": {
        "functionCallingConfig": {"mode": "ANY", "allowedFunctionNames": ["get_time"]}
    },
}
payload = json.loads(post(f"/v1beta/models/{MODEL}:generateContent", body))
calls = tool_calls(payload)
results.append(
    report(
        "forced ANY",
        bool(calls) and calls[0]["name"] == "get_time",
        f"calls={calls}",
    )
)

# 3) 工具结果回填（多轮，必须带回 thoughtSignature）
print("\n--- 3) functionResponse 回填后续轮（带 thoughtSignature）---", flush=True)
first = json.loads(post(f"/v1beta/models/{MODEL}:generateContent", body))
call = tool_calls(first)[0]
model_part: dict = {
    "functionCall": {"name": call["name"], "args": call["args"]},
}
if call.get("_signature"):
    model_part["thoughtSignature"] = call["_signature"]
body2 = {
    "contents": [
        {"role": "user", "parts": [{"text": "随便说点什么。"}]},
        {"role": "model", "parts": [model_part]},
        {
            "role": "user",
            "parts": [
                {
                    "functionResponse": {
                        "name": call["name"],
                        "response": {"result": "2026-11-19 19:05:00"},
                    }
                }
            ],
        },
    ],
    "tools": [WEATHER_TOOL],
    "toolConfig": {"functionCallingConfig": {"mode": "AUTO"}},
}
payload = json.loads(post(f"/v1beta/models/{MODEL}:generateContent", body2))
text = visible_text(payload)
results.append(
    report("tool round trip", bool(text), f"sig={bool(call.get('_signature'))} finish={payload['candidates'][0].get('finishReason')} text={text[:60]!r}")
)

# 4) 流式 + AUTO 工具：functionCall 必须出现在 SSE 里
print("\n--- 4) 流式工具调用 ---", flush=True)
raw = post(
    f"/v1beta/models/{MODEL}:streamGenerateContent?alt=sse",
    {
        "contents": [{"role": "user", "parts": [{"text": "查一下北京天气。"}]}],
        "tools": [WEATHER_TOOL],
        "toolConfig": {"functionCallingConfig": {"mode": "AUTO"}},
    },
)
names = []
finish = None
for line in raw.splitlines():
    if not line.startswith("data:"):
        continue
    try:
        chunk = json.loads(line[5:].strip())
    except ValueError:
        continue
    for cand in chunk.get("candidates") or []:
        if cand.get("finishReason"):
            finish = cand["finishReason"]
        for part in (cand.get("content") or {}).get("parts") or []:
            if part.get("functionCall"):
                names.append(part["functionCall"].get("name"))
results.append(
    report("stream tool call", bool(names), f"calls={names} finish={finish}")
)

# 5) 抗截断回归：无工具 + 极小上限应触发续写
print("\n--- 5) 抗截断回归（无工具，maxOutputTokens=300）---", flush=True)
payload = json.loads(
    post(
        f"/v1beta/models/{MODEL}:generateContent",
        {
            "contents": [
                {"role": "user", "parts": [{"text": "请写一段约 400 字的散文，主题是清晨的菜市场。"}]}
            ],
            "generationConfig": {"maxOutputTokens": 300},
        },
    )
)
text = visible_text(payload)
usage = payload.get("usageMetadata") or {}
results.append(
    report(
        "anti truncation still fires",
        usage.get("totalTokenCount", 0) > 300,
        f"finish={payload['candidates'][0].get('finishReason')} len={len(text)} usage={usage.get('totalTokenCount')}",
    )
)

# 6) 工具 + 极小上限：不得把工具调用续写坏
print("\n--- 6) 工具 + 极小上限（不得续写污染）---", flush=True)
payload = json.loads(
    post(
        f"/v1beta/models/{MODEL}:generateContent",
        {
            "contents": [{"role": "user", "parts": [{"text": "杭州天气？"}]}],
            "tools": [WEATHER_TOOL],
            "toolConfig": {"functionCallingConfig": {"mode": "AUTO"}},
            "generationConfig": {"maxOutputTokens": 120},
        },
    )
)
calls = tool_calls(payload)
text = visible_text(payload)
ok = bool(calls) or bool(text)
results.append(
    report(
        "tool not corrupted",
        ok,
        f"calls={calls} textLen={len(text)} finish={payload['candidates'][0].get('finishReason')}",
    )
)

print(f"\n===== {sum(results)}/{len(results)} PASS =====", flush=True)
