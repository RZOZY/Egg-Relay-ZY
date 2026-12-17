"""Local-only Mihomo (Clash Meta) outbound proxy manager for Egg-Relay-ZY.

Strictly binds mixed-port (7890) and external-controller (9090) to 127.0.0.1 with
`allow-lan: false` so the VPS NEVER exposes a public proxy/VPN (100% Altare TOS compliant).
Only local `aistudio-api` uses `http://127.0.0.1:7890` to reach Google AI Studio cleanly.
"""

from __future__ import annotations

import asyncio
import os
import secrets
from pathlib import Path
from typing import Any

import httpx
import yaml

from .db import get_data_dir

DEFAULT_PROXY_GROUP = "AI-PROXY"
DEFAULT_AUTO_GROUP = "AI-AUTO"
DEFAULT_TEST_URL = "https://aistudio.google.com/generate_204"


def mihomo_dir() -> Path:
    d = get_data_dir() / "mihomo"
    d.mkdir(parents=True, exist_ok=True)
    return d


def mihomo_config_path() -> Path:
    return mihomo_dir() / "config.yaml"


def mihomo_controller_url() -> str:
    return os.getenv("MIHOMO_API_URL", "http://127.0.0.1:9090").rstrip("/")


def mihomo_proxy_port() -> int:
    try:
        return int(os.getenv("MIHOMO_MIXED_PORT", "7890"))
    except ValueError:
        return 7890


def get_controller_secret() -> str:
    env_sec = (os.getenv("MIHOMO_SECRET") or "").strip()
    if env_sec:
        return env_sec
    sf = mihomo_dir() / ".controller_secret"
    if sf.is_file():
        val = sf.read_text(encoding="utf-8").strip()
        if val:
            return val
    val = secrets.token_hex(16)
    sf.write_text(val, encoding="utf-8")
    try:
        os.chmod(sf, 0o600)
    except OSError:
        pass
    return val


def _mihomo_headers() -> dict[str, str]:
    sec = get_controller_secret()
    return {"Authorization": f"Bearer {sec}"} if sec else {}


def build_safe_mihomo_config(raw_yaml_text: str) -> tuple[dict[str, Any], list[str]]:
    """Parse a Clash/Mihomo YAML subscription and produce a hardened 127.0.0.1-only config."""
    parsed = yaml.safe_load(raw_yaml_text)
    if not isinstance(parsed, dict):
        raise ValueError("订阅内容不是有效的 Clash YAML 格式（顶层必须是字典）")
    raw_proxies = parsed.get("proxies")
    if not isinstance(raw_proxies, list) or not raw_proxies:
        raise ValueError("订阅中未找到任何有效节点（proxies 为空）")

    proxies: list[dict[str, Any]] = []
    names: list[str] = []
    seen: set[str] = set()
    for p in raw_proxies:
        if not isinstance(p, dict):
            continue
        name = str(p.get("name") or "").strip()
        if not name or not p.get("server") or not p.get("type"):
            continue
        if name in seen:
            continue
        seen.add(name)
        proxies.append(p)
        names.append(name)

    if not proxies:
        raise ValueError("订阅解析后没有可用的代理节点")

    safe_cfg: dict[str, Any] = {
        "mixed-port": mihomo_proxy_port(),
        "bind-address": "127.0.0.1",
        "allow-lan": False,
        "mode": "rule",
        "log-level": "warning",
        "ipv6": False,
        "external-controller": "127.0.0.1:9090",
        "secret": get_controller_secret(),
        "dns": {
            "enable": True,
            "listen": "127.0.0.1:1053",
            "enhanced-mode": "redir-host",
            "nameserver": ["1.1.1.1", "8.8.8.8"],
        },
        "proxies": proxies,
        "proxy-groups": [
            {
                "name": DEFAULT_PROXY_GROUP,
                "type": "select",
                "proxies": [DEFAULT_AUTO_GROUP, "DIRECT", *names],
            },
            {
                "name": DEFAULT_AUTO_GROUP,
                "type": "url-test",
                "proxies": names,
                "url": DEFAULT_TEST_URL,
                "interval": 300,
                "tolerance": 80,
            },
        ],
        "rules": [
            "IP-CIDR,127.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
            "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
            f"MATCH,{DEFAULT_PROXY_GROUP}",
        ],
    }
    return safe_cfg, names


def write_default_direct_config_if_missing() -> Path:
    """Create a minimal safe local-only Mihomo config so Mihomo boots cleanly before subscription import."""
    cfg_path = mihomo_config_path()
    if cfg_path.is_file():
        return cfg_path
    minimal = {
        "mixed-port": mihomo_proxy_port(),
        "bind-address": "127.0.0.1",
        "allow-lan": False,
        "mode": "rule",
        "log-level": "warning",
        "external-controller": "127.0.0.1:9090",
        "secret": get_controller_secret(),
        "proxies": [],
        "proxy-groups": [
            {"name": DEFAULT_PROXY_GROUP, "type": "select", "proxies": ["DIRECT"]},
        ],
        "rules": [f"MATCH,{DEFAULT_PROXY_GROUP}"],
    }
    cfg_path.write_text(
        yaml.safe_dump(minimal, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return cfg_path


async def import_subscription(
    client: httpx.AsyncClient,
    subscription_url: str,
) -> dict[str, Any]:
    """Download a Clash YAML subscription, build hardened 127.0.0.1 config, and hot-reload Mihomo."""
    url = subscription_url.strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("订阅链接必须以 http:// 或 https:// 开头")

    resp = await client.get(
        url,
        headers={"User-Agent": "clash.meta/1.18.0 mihomo"},
        follow_redirects=True,
        timeout=25.0,
    )
    if resp.status_code != 200:
        raise ValueError(f"下载订阅失败（HTTP {resp.status_code}）")

    safe_cfg, names = build_safe_mihomo_config(resp.text)
    cfg_path = mihomo_config_path()
    tmp_path = cfg_path.with_suffix(".yaml.tmp")
    tmp_path.write_text(
        yaml.safe_dump(safe_cfg, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    os.replace(tmp_path, cfg_path)

    reloaded = False
    reload_msg = ""
    try:
        r = await client.put(
            f"{mihomo_controller_url()}/configs?force=true",
            headers=_mihomo_headers(),
            json={"path": str(cfg_path.resolve())},
            timeout=8.0,
        )
        reloaded = r.status_code in (200, 204)
        reload_msg = "热重载成功" if reloaded else f"热重载返回 HTTP {r.status_code}"
    except Exception as exc:
        reload_msg = f"配置已写入磁盘，但未连接到本机 Mihomo API（{str(exc)[:100]}）"

    return {
        "ok": True,
        "node_count": len(names),
        "nodes": names,
        "config_path": str(cfg_path),
        "reloaded": reloaded,
        "reload_message": reload_msg,
    }


async def get_mihomo_status(client: httpx.AsyncClient) -> dict[str, Any]:
    """Query live Mihomo controller for active node, groups, and cached delays."""
    base = mihomo_controller_url()
    hdrs = _mihomo_headers()
    result: dict[str, Any] = {
        "reachable": False,
        "controller": base,
        "proxy_url": f"http://127.0.0.1:{mihomo_proxy_port()}",
        "active_node": "",
        "auto_resolved_node": "",
        "nodes": [],
        "config_exists": mihomo_config_path().is_file(),
        "error": "",
    }
    try:
        r = await client.get(f"{base}/proxies", headers=hdrs, timeout=3.0)
        if r.status_code != 200:
            result["error"] = f"Mihomo API HTTP {r.status_code}"
            return result
        proxies = (r.json() or {}).get("proxies") or {}
        result["reachable"] = True
        grp = proxies.get(DEFAULT_PROXY_GROUP) or {}
        auto_grp = proxies.get(DEFAULT_AUTO_GROUP) or {}
        result["active_node"] = str(grp.get("now") or "")
        result["auto_resolved_node"] = str(auto_grp.get("now") or "")
        candidates = grp.get("all") or []
        node_items = []
        for name in candidates:
            info = proxies.get(name) or {}
            hist = info.get("history") or []
            delay = int(hist[-1].get("delay", 0)) if hist and isinstance(hist[-1], dict) else 0
            node_items.append(
                {
                    "name": str(name),
                    "type": str(info.get("type") or ""),
                    "delay_ms": delay,
                    "selected": str(name) == result["active_node"],
                }
            )
        result["nodes"] = node_items
    except Exception as exc:
        result["error"] = str(exc)[:120]
    return result


async def select_mihomo_node(client: httpx.AsyncClient, node_name: str) -> tuple[bool, str]:
    base = mihomo_controller_url()
    try:
        r = await client.put(
            f"{base}/proxies/{DEFAULT_PROXY_GROUP}",
            headers=_mihomo_headers(),
            json={"name": node_name},
            timeout=5.0,
        )
        if r.status_code in (200, 204):
            return True, f"已切换出口节点为：{node_name}"
        return False, f"切换失败（HTTP {r.status_code}）: {r.text[:120]}"
    except Exception as exc:
        return False, f"连接 Mihomo 失败: {exc}"


async def test_nodes_delay(
    client: httpx.AsyncClient,
    node_names: list[str] | None = None,
    test_url: str = DEFAULT_TEST_URL,
    timeout_ms: int = 4000,
) -> dict[str, int]:
    """Test latency of proxy nodes directly against Google AI Studio."""
    base = mihomo_controller_url()
    hdrs = _mihomo_headers()
    if not node_names:
        st = await get_mihomo_status(client)
        node_names = [
            n["name"]
            for n in st.get("nodes", [])
            if n["name"] not in (DEFAULT_AUTO_GROUP, "DIRECT")
        ][:40]

    sem = asyncio.Semaphore(8)
    delays: dict[str, int] = {}

    async def _probe(name: str) -> None:
        async with sem:
            try:
                from urllib.parse import quote

                r = await client.get(
                    f"{base}/proxies/{quote(name, safe='')}/delay",
                    params={"timeout": str(timeout_ms), "url": test_url},
                    headers=hdrs,
                    timeout=(timeout_ms / 1000.0) + 2.0,
                )
                if r.status_code == 200:
                    delays[name] = int((r.json() or {}).get("delay") or 0)
                else:
                    delays[name] = -1
            except Exception:
                delays[name] = -1

    await asyncio.gather(*(_probe(n) for n in node_names))
    return delays
