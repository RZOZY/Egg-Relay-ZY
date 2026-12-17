from __future__ import annotations

import asyncio
import unittest
from unittest.mock import patch

import httpx

from aistudio_api.application import moon_upstream


class TestMoonUpstream(unittest.IsolatedAsyncioTestCase):
    def test_prefix_and_model_list(self):
        fake_up = {
            "id": "moon",
            "name": "moon",
            "enabled": True,
            "base_url": "https://example.invalid",
            "api_key": "sk-test",
            "prefix": "moon-",
            "max_concurrency": 1,
        }
        with patch.object(moon_upstream, "load_upstreams", return_value=[fake_up]), patch.object(
            moon_upstream,
            "DEFAULT_MODELS",
            ("gemini-4-neon", "gemini-4-carbon"),
        ):
            self.assertTrue(moon_upstream.is_moon_model("moon-gemini-4-neon"))
            self.assertFalse(moon_upstream.is_moon_model("gemini-4-neon"))
            self.assertEqual(
                moon_upstream.strip_prefix("moon-gemini-4-carbon-search"),
                "gemini-4-carbon-search",
            )
            models = moon_upstream.list_prefixed_models()
            self.assertIn("moon-gemini-4-neon", models)
            self.assertIn("moon-gemini-4-carbon", models)
            self.assertTrue(all(m.startswith("moon-") for m in models))

    async def test_strict_one_concurrency_non_stream(self):
        active = 0
        max_active = 0
        seen_models: list[str] = []
        fake_up = {
            "id": "moon",
            "name": "moon",
            "enabled": True,
            "base_url": "https://example.invalid",
            "api_key": "sk-test",
            "prefix": "moon-",
            "max_concurrency": 1,
        }

        class FakeClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def post(self, url, headers=None, json=None):
                nonlocal active, max_active
                active += 1
                max_active = max(max_active, active)
                seen_models.append(json["model"])
                await asyncio.sleep(0.05)
                active -= 1
                return httpx.Response(200, json={"id": "ok", "choices": []})

        body = {
            "model": "moon-gemini-4-neon",
            "messages": [{"role": "user", "content": "hi"}],
            "stream": False,
        }
        with patch.object(
            moon_upstream, "load_upstreams", return_value=[fake_up]
        ), patch.object(moon_upstream.httpx, "AsyncClient", FakeClient):
            r1, r2 = await asyncio.gather(
                moon_upstream.forward_openai_chat(body, "moon-gemini-4-neon"),
                moon_upstream.forward_openai_chat(body, "moon-gemini-4-neon"),
            )
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(max_active, 1)
        self.assertEqual(seen_models, ["gemini-4-neon", "gemini-4-neon"])

    async def test_strict_one_concurrency_stream(self):
        active = 0
        max_active = 0
        fake_up = {
            "id": "moon",
            "name": "moon",
            "enabled": True,
            "base_url": "https://example.invalid",
            "api_key": "sk-test",
            "prefix": "moon-",
            "max_concurrency": 1,
        }

        class FakeResp:
            status_code = 200
            headers = {"content-type": "text/event-stream"}

            async def aiter_raw(self):
                await asyncio.sleep(0.04)
                yield b'data: {"choices":[{"delta":{"content":"hi"}}]}\n\n'
                yield b"data: [DONE]\n\n"

            async def aclose(self):
                nonlocal active
                active -= 1

        class FakeClient:
            def __init__(self, *args, **kwargs):
                pass

            def build_request(self, method, url, headers=None, json=None):
                return httpx.Request(method, url)

            async def send(self, req, stream=False):
                nonlocal active, max_active
                active += 1
                max_active = max(max_active, active)
                return FakeResp()

            async def aclose(self):
                pass

        async def consume(resp):
            chunks = []
            async for chunk in resp.body_iterator:
                chunks.append(chunk)
            return b"".join(chunks)

        body = {
            "model": "moon-gemini-4-carbon",
            "messages": [{"role": "user", "content": "hi"}],
            "stream": True,
        }
        async def run_one():
            resp = await moon_upstream.forward_openai_chat(body, "moon-gemini-4-carbon")
            return await consume(resp)

        with patch.object(
            moon_upstream, "load_upstreams", return_value=[fake_up]
        ), patch.object(moon_upstream.httpx, "AsyncClient", FakeClient):
            out1, out2 = await asyncio.gather(run_one(), run_one())
        self.assertIn(b"[DONE]", out1)
        self.assertIn(b"[DONE]", out2)
        self.assertEqual(max_active, 1)

    async def test_wrap_segmented_response_stream_and_nonstream(self):
        import json
        from fastapi.responses import Response, StreamingResponse
        from aistudio_api.api.routes_openai import _wrap_segmented_response

        nonstream_payload = json.dumps(
            {
                "id": "chatcmpl-1",
                "object": "chat.completion",
                "model": "moon-gemini-4-neon",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "final",
                                        "arguments": '{"idx":0,"content":"hello segmented","more":false}',
                                    },
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
            }
        ).encode("utf-8")
        wrapped_non = await _wrap_segmented_response(
            Response(content=nonstream_payload, status_code=200, media_type="application/json"),
            "流式扛截断-moon-gemini-4-neon",
            False,
        )
        non_obj = json.loads(wrapped_non.body.decode("utf-8"))
        self.assertEqual(non_obj["choices"][0]["message"]["content"], "hello segmented")
        self.assertEqual(non_obj["choices"][0]["finish_reason"], "stop")

        async def sse_src():
            yield b'data: {"id":"1","object":"chat.completion.chunk","choices":[{"index":0,"delta":{"role":"assistant","tool_calls":[{"index":0,"id":"c1","type":"function","function":{"name":"final","arguments":"{\\"idx\\":0,\\"content\\":\\"hi stream\\",\\"more\\":false}"}}]}}]}\n\n'
            yield b'data: {"id":"1","object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":"tool_calls"}]}\n\n'
            yield b"data: [DONE]\n\n"

        wrapped_stream = await _wrap_segmented_response(
            StreamingResponse(sse_src(), status_code=200, media_type="text/event-stream"),
            "流式扛截断-moon-gemini-4-neon",
            True,
        )
        chunks = [c async for c in wrapped_stream.body_iterator]
        full = b"".join(chunks).decode("utf-8")
        self.assertIn("hi stream", full)
        self.assertIn("[DONE]", full)


if __name__ == "__main__":
    unittest.main()
