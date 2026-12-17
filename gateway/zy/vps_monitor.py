"""Built-in VPS telemetry, service health checks, and log tailing for Egg-Relay-ZY."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import httpx

from .db import get_data_dir

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None  # type: ignore[assignment]

_NET_LOCK = threading.Lock()
_LAST_NET: tuple[float, int, int] | None = None
_START_TIME = time.time()


def get_vps_metrics() -> dict[str, Any]:
    """Return real-time VPS CPU, memory, disk, network rate, and uptime telemetry."""
    global _LAST_NET
    now = time.time()
    out: dict[str, Any] = {
        "hostname": platform.node(),
        "os": f"{platform.system()} {platform.release()}",
        "arch": platform.machine(),
        "gateway_uptime_sec": int(now - _START_TIME),
        "cpu_percent": 0.0,
        "cpu_cores": os.cpu_count() or 1,
        "load_avg": [],
        "mem_used_mb": 0,
        "mem_total_mb": 0,
        "mem_percent": 0.0,
        "disk_used_gb": 0.0,
        "disk_total_gb": 0.0,
        "disk_percent": 0.0,
        "net_rx_kbps": 0.0,
        "net_tx_kbps": 0.0,
        "net_rx_total_mb": 0.0,
        "net_tx_total_mb": 0.0,
        "boot_uptime_sec": 0,
    }
    if psutil is None:
        return out

    try:
        out["cpu_percent"] = round(float(psutil.cpu_percent(interval=0.0)), 1)
    except Exception:
        pass
    try:
        if hasattr(os, "getloadavg"):
            out["load_avg"] = [round(x, 2) for x in os.getloadavg()]
    except Exception:
        pass
    try:
        vm = psutil.virtual_memory()
        out["mem_used_mb"] = int(vm.used // (1024 * 1024))
        out["mem_total_mb"] = int(vm.total // (1024 * 1024))
        out["mem_percent"] = round(float(vm.percent), 1)
    except Exception:
        pass
    try:
        du = shutil.disk_usage(str(get_data_dir().parent))
        out["disk_used_gb"] = round(du.used / (1024**3), 2)
        out["disk_total_gb"] = round(du.total / (1024**3), 2)
        out["disk_percent"] = round((du.used / max(1, du.total)) * 100.0, 1)
    except Exception:
        pass
    try:
        out["boot_uptime_sec"] = max(0, int(now - psutil.boot_time()))
    except Exception:
        pass
    try:
        nio = psutil.net_io_counters()
        if nio is not None:
            out["net_rx_total_mb"] = round(nio.bytes_recv / (1024 * 1024), 1)
            out["net_tx_total_mb"] = round(nio.bytes_sent / (1024 * 1024), 1)
            with _NET_LOCK:
                if _LAST_NET is not None:
                    dt = max(0.1, now - _LAST_NET[0])
                    out["net_rx_kbps"] = round(max(0, nio.bytes_recv - _LAST_NET[1]) / 1024.0 / dt, 1)
                    out["net_tx_kbps"] = round(max(0, nio.bytes_sent - _LAST_NET[2]) / 1024.0 / dt, 1)
                _LAST_NET = (now, nio.bytes_recv, nio.bytes_sent)
    except Exception:
        pass
    return out


def _proc_running(substr: str) -> bool:
    if psutil is None:
        return False
    target = substr.lower()
    try:
        for p in psutil.process_iter(["name", "cmdline"]):
            name = str(p.info.get("name") or "").lower()
            cmd = " ".join(p.info.get("cmdline") or []).lower()
            if target in name or target in cmd:
                return True
    except Exception:
        pass
    return False


async def check_services_health(
    client: httpx.AsyncClient,
    *,
    upstream_url: str,
    mihomo_api_url: str,
) -> dict[str, dict[str, Any]]:
    """Probe gateway, aistudio-api, mihomo, and cloudflared health."""
    services: dict[str, dict[str, Any]] = {
        "gateway": {"online": True, "detail": "运行中"},
        "aistudio_api": {"online": False, "detail": "未连接"},
        "mihomo": {"online": False, "detail": "未运行"},
        "cloudflared": {
            "online": _proc_running("cloudflared"),
            "detail": "进程运行中" if _proc_running("cloudflared") else "未检测到隧道进程",
        },
    }
    try:
        r = await client.get(f"{upstream_url.rstrip('/')}/health", timeout=2.5)
        services["aistudio_api"] = {
            "online": r.status_code == 200,
            "detail": f"HTTP {r.status_code}",
        }
    except Exception as exc:
        services["aistudio_api"] = {"online": False, "detail": str(exc)[:100]}

    try:
        r = await client.get(f"{mihomo_api_url.rstrip('/')}/version", timeout=2.0)
        if r.status_code in (200, 401):
            ver = ""
            if r.status_code == 200:
                ver = str((r.json() or {}).get("version") or "")
            services["mihomo"] = {"online": True, "detail": f"运行中 {ver}".strip()}
    except Exception as exc:
        services["mihomo"] = {"online": False, "detail": str(exc)[:100]}

    return services


def tail_component_log(component: str, lines: int = 120) -> str:
    """Safely tail the last N lines of a known component log file."""
    repo_root = Path(__file__).resolve().parents[2]
    data_dir = get_data_dir()
    mapping = {
        "gateway": [data_dir / "logs" / "gateway.log", repo_root / "gateway" / "cache" / "gateway.log"],
        "aistudio": [data_dir / "logs" / "aistudio.log", repo_root / "aistudio-api" / "data" / "aistudio.log"],
        "mihomo": [data_dir / "logs" / "mihomo.log", data_dir / "mihomo" / "mihomo.log"],
        "cloudflared": [data_dir / "logs" / "cloudflared.log", repo_root / "cloudflared" / "quick-gw.log"],
    }
    candidates = mapping.get(component.strip().lower(), [])
    target = next((p for p in candidates if p.is_file()), None)
    if target is None:
        return f"暂无 {component} 日志文件（服务可能运行在前台终端或尚未产生日志）。"
    try:
        raw = target.read_text(encoding="utf-8", errors="replace").splitlines()
        limit = max(10, min(int(lines), 500))
        return "\n".join(raw[-limit:])
    except Exception as exc:
        return f"读取日志失败: {exc}"


def restart_systemd_service(component: str) -> tuple[bool, str]:
    """Optionally restart a managed systemd unit on Linux VPS (allowlisted names only)."""
    unit_map = {
        "gateway": "egg-relay-gateway",
        "aistudio": "egg-relay-aistudio",
        "mihomo": "egg-relay-mihomo",
        "cloudflared": "egg-relay-tunnel",
    }
    unit = unit_map.get(component.strip().lower())
    if not unit:
        return False, f"不支持重启未知组件: {component}"
    if platform.system().lower() != "linux" or shutil.which("systemctl") is None:
        return False, "当前环境不是 systemd Linux 主机（若在 Docker 中请使用 docker compose restart）。"
    try:
        proc = subprocess.run(
            ["systemctl", "restart", unit],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0:
            return True, f"已重启服务 {unit}"
        return False, (proc.stderr or proc.stdout or f"exit={proc.returncode}")[:300]
    except Exception as exc:
        return False, str(exc)[:200]
