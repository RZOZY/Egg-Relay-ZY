"""验证「分模型号池」：每个模型独立指针，互不影响。

判定依据全部来自 /rotation 的 model_cursors（权威），不依赖 /api/accounts/active 的时序。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8080"
KEY = "aistudio-api"
PW = (
    open(
        str(Path(__file__).resolve().parent.parent / ".env"), encoding="utf-8"
    )
    .read()
    .split("AISTUDIO_WEB_PASSWORD=")[1]
    .split("\n")[0]
    .strip()
)

MA = "gemini-3.5-flash-lite"
MB = "gemini-3.1-pro-preview"


def rotation() -> dict:
    req = urllib.request.Request(
        BASE + "/rotation", headers={"Authorization": f"Bearer {PW}"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())


def call(model: str) -> str:
    body = {"contents": [{"role": "user", "parts": [{"text": "只回复 ok"}]}]}
    req = urllib.request.Request(
        f"{BASE}/v1beta/models/{model}:generateContent",
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": KEY},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=240) as resp:
            resp.read()
        return "OK"
    except urllib.error.HTTPError as exc:
        exc.read()
        return f"HTTP{exc.code}"
    except Exception as exc:  # noqa: BLE001
        return type(exc).__name__


def cursors() -> dict[str, str]:
    return rotation().get("model_cursors", {})


def show(tag: str, model: str, before: dict, after: dict, result: str) -> None:
    key = model
    print(
        f"{tag:<12} {result:<8} {model:<26} "
        f"本次指针={str(before.get(key, '-')):<14} → 下次={str(after.get(key, '-')):<14}",
        flush=True,
    )


def main() -> None:
    pool = rotation().get("pool", [])
    print(f"号池顺序（按 id 排序）：{pool}\n")

    for step, (model, tag) in enumerate(
        [(MA, "A#1"), (MA, "A#2"), (MB, "B#1"), (MA, "A#3"), (MB, "B#2"), (MB, "B#3")],
        start=1,
    ):
        before = cursors()
        result = call(model)
        after = cursors()
        show(tag, model, before, after, result)

        # 同时打印另一个模型的指针，证明它没被影响
        other = MB if model == MA else MA
        same = before.get(other) == after.get(other)
        print(
            f"{'':<12} {'':<8} └─ 另一模型 {other} 指针 "
            f"{before.get(other, '-')} == {after.get(other, '-')} → "
            f"{'未受影响 ✓' if same else '被改动了 ✗'}",
            flush=True,
        )

    print("\n最终指针：")
    for model, acc in cursors().items():
        print(f"  {model:<28} → {acc}")


if __name__ == "__main__":
    main()
