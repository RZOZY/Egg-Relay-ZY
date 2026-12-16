"""解除账号「登录态失效」隔离，让 rotator 重新纳入调度。

背景：`AccountStats.session_expired` 是一次性粘滞标记 —— 一旦置位，后台 Cookie 轮换
巡检（`_cookie_rotation_loop`，每 60s）会直接 `continue` 跳过该账号，不会再探测，
于是账号永久不可用，除非显式清除。清除入口有两个：

  POST /api/accounts/{id}/activate      → rotator.clear_cooldown(account.id)
  POST /rotation/clear-cooldown         → rotator.clear_cooldown(account_id, model)

用法（先导入新鲜 Cookie，再跑本脚本，顺序不能反）：

    python scripts/revive_accounts.py                # 全部账号
    python scripts/revive_accounts.py acc_xxx        # 指定账号
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8080"


def web_password() -> str:
    env_path = ROOT / ".env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("AISTUDIO_WEB_PASSWORD="):
                return line.split("=", 1)[1].strip()
    return ""


def call(path: str, password: str, method: str = "POST") -> tuple[int, str]:
    req = urllib.request.Request(
        BASE + path,
        data=b"" if method == "POST" else None,
        headers={"Authorization": f"Bearer {password}"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def main() -> int:
    password = web_password()
    if not password:
        print("未在 .env 里找到 AISTUDIO_WEB_PASSWORD，无法调用管理接口")
        return 1

    status, body = call("/api/accounts", password, method="GET")
    if status != 200:
        print(f"读取账号列表失败 HTTP {status}: {body[:200]}")
        return 1
    accounts = json.loads(body)
    targets = sys.argv[1:] or [a["id"] for a in accounts]

    status, body = call("/rotation", password, method="GET")
    rotation = json.loads(body) if status == 200 else {}
    raw_accounts = rotation.get("accounts") or {}
    if isinstance(raw_accounts, dict):
        stats = {
            key: value
            for key, value in raw_accounts.items()
            if isinstance(value, dict)
        }
    else:
        stats = {
            item["account_id"]: item
            for item in raw_accounts
            if isinstance(item, dict) and item.get("account_id")
        }
        for key, value in stats.items():
            value.setdefault("account_id", key)

    print(f"共 {len(targets)} 个待处理账号\n")
    for account_id in targets:
        info = next((a for a in accounts if a["id"] == account_id), None)
        email = (info or {}).get("email") or "?"
        before = stats.get(account_id, {}).get("session_expired")
        code, resp = call(f"/api/accounts/{account_id}/activate", password)
        print(
            f"{account_id} {email}: session_expired={before} → HTTP {code}"
            + ("" if code == 200 else f"  {resp[:160]}")
        )
    print("\n完成。若 Cookie 仍是旧的，60s 内后台巡检会重新探测并再次标记失效。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
