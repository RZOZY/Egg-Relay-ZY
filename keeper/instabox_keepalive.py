"""InstaBox keepalive & proactive auto-renew daemon.

1. Checks cloud relay health every 10 minutes and pings the public endpoint
   (prevents 30-minute idle suspension).
2. Dynamically tracks `runStartedAt + maxRunMinutes` and performs
   `pause -> resume -> start.sh` before hitting the runtime cap.
"""

from __future__ import annotations

import logging
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

try:
    from dotenv import load_dotenv

    _REPO_ROOT = Path(__file__).resolve().parents[1]
    load_dotenv(_REPO_ROOT / ".env", override=False)
    load_dotenv(override=False)
except ImportError:
    pass

API_BASE = os.getenv("INSTABOX_API_BASE", "https://api.instabox.sh").rstrip("/")
API_KEY = os.getenv("INSTABOX_API_KEY", "").strip()
MACHINE_ID = os.getenv("INSTABOX_MACHINE_ID", "").strip()
PUBLIC_PING_URL = os.getenv("RELAY_PING_URL", "").strip()
PROXY_URL = os.getenv("RELAY_PROXY_URL", "").strip() or None

PING_INTERVAL_SEC = int(os.getenv("KEEPALIVE_PING_INTERVAL", "600"))
RENEW_BEFORE_SEC = int(os.getenv("KEEPALIVE_RENEW_BEFORE", "360"))
CHECK_INTERVAL_SEC = int(os.getenv("KEEPALIVE_CHECK_INTERVAL", "60"))

LOG_PATH = Path(os.getenv("KEEPALIVE_LOG_PATH", "instabox-keepalive.log"))

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("instabox-keepalive")


def _headers(json_body: bool = False) -> dict[str, str]:
    h = {"X-API-Key": API_KEY}
    if json_body:
        h["Content-Type"] = "application/json"
        h["Idempotency-Key"] = str(uuid.uuid4())
    return h


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None


def get_machine(client: httpx.Client) -> dict:
    r = client.get(f"{API_BASE}/v1/machines/{MACHINE_ID}", headers=_headers(), timeout=20)
    r.raise_for_status()
    data = r.json()
    return data.get("machine", data)


def exec_cmd(client: httpx.Client, cmd: str, timeout: float = 40.0) -> dict:
    r = client.post(
        f"{API_BASE}/v1/machines/{MACHINE_ID}/exec",
        headers=_headers(json_body=True),
        json={"cmd": cmd},
        timeout=timeout,
    )
    r.raise_for_status()
    return r.json()


def post_lifecycle(client: httpx.Client, action: str) -> None:
    r = client.post(
        f"{API_BASE}/v1/machines/{MACHINE_ID}/{action}",
        headers=_headers(json_body=True),
        json={},
        timeout=30,
    )
    r.raise_for_status()


def wait_for_state(
    client: httpx.Client,
    target_states: set[str],
    require_ready: bool = False,
    timeout_sec: int = 120,
) -> dict:
    deadline = time.monotonic() + timeout_sec
    last_state = None
    while time.monotonic() < deadline:
        m = get_machine(client)
        state = m.get("state")
        ready = bool((m.get("runtime") or {}).get("ready"))
        if state != last_state:
            log.info("machine state -> %s (ready=%s)", state, ready)
            last_state = state
        if state in target_states and (not require_ready or ready):
            return m
        time.sleep(3)
    raise TimeoutError(f"Timed out waiting for {target_states}, last={last_state}")


def _is_placeholder(val: str) -> bool:
    low = (val or "").strip().lower()
    return not low or low.startswith(("ibk_your_", "m_your_", "replace_with", "your_"))


def ensure_relay_started(client: httpx.Client) -> None:
    gw_port = int(os.getenv("GATEWAY_PORT", "3001"))
    ai_port = int(os.getenv("AISTUDIO_PORT", "8080"))
    remote_dir = os.getenv("KEEPALIVE_REMOTE_DIR", "/data/relay").rstrip("/")
    start_cmd = os.getenv("KEEPALIVE_REMOTE_START_CMD", f"bash {remote_dir}/start.sh")

    check_aistudio = os.getenv("KEEPALIVE_CHECK_AISTUDIO", "").strip().lower()
    check_cf = os.getenv("KEEPALIVE_CHECK_CLOUDFLARED", "").strip().lower()
    check_ts = os.getenv("KEEPALIVE_CHECK_TAILSCALE", "").strip().lower()

    checks = [f"curl -sf http://127.0.0.1:{gw_port}/__gateway/health >/dev/null"]
    if check_aistudio in {"1", "true", "yes"}:
        checks.append(f"curl -sf http://127.0.0.1:{ai_port}/health >/dev/null")
    elif check_aistudio not in {"0", "false", "no"}:
        checks.append(
            f"( [ ! -d '{remote_dir}/aistudio-api' ] || curl -sf http://127.0.0.1:{ai_port}/health >/dev/null )"
        )

    if check_cf in {"1", "true", "yes"}:
        checks.append("pgrep -x cloudflared >/dev/null")
    elif check_cf not in {"0", "false", "no"}:
        checks.append(
            f"( [ ! -f '{remote_dir}/cloudflared/config.yml' ] || pgrep -x cloudflared >/dev/null )"
        )

    if check_ts in {"1", "true", "yes"}:
        checks.append("tailscale status >/dev/null 2>&1")
    elif check_ts not in {"0", "false", "no"}:
        checks.append(
            f"( [ ! -d '{remote_dir}/tailscale-state' ] || tailscale status >/dev/null 2>&1 )"
        )

    probe = " && ".join(checks) + f" && echo ALL_OK || ({start_cmd} && sleep 3 && echo RESTARTED)"
    res = exec_cmd(client, probe, timeout=60)
    out = (res.get("stdout") or "").strip()
    log.info("relay check: %s", out or f"exit={res.get('exitCode')}")


def renew_machine(client: httpx.Client, m: dict) -> None:
    state = m.get("state")
    cooldown = _parse_iso(m.get("cooldownUntil"))
    now = datetime.now(timezone.utc)
    if cooldown and cooldown > now:
        wait_s = min(int((cooldown - now).total_seconds()) + 2, 300)
        log.warning("machine in cooldown until %s; sleeping %ds", cooldown.isoformat(), wait_s)
        time.sleep(wait_s)

    if state == "running":
        log.info("proactive renew: pausing machine before maxRunMinutes cap...")
        post_lifecycle(client, "pause")
        m = wait_for_state(client, {"paused", "stopped"}, timeout_sec=120)
        state = m.get("state")
        time.sleep(2)

    if state in {"paused", "suspended"}:
        log.info("resuming machine...")
        post_lifecycle(client, "resume")
    elif state in {"stopped", "off"}:
        log.info("starting machine...")
        post_lifecycle(client, "start")

    m = wait_for_state(client, {"running"}, require_ready=True, timeout_sec=150)
    log.info("machine running again; new runStartedAt=%s", m.get("runStartedAt"))
    ensure_relay_started(client)


def ping_public() -> None:
    if not PUBLIC_PING_URL:
        return
    try:
        with httpx.Client(proxy=PROXY_URL, timeout=15) as pc:
            r = pc.get(PUBLIC_PING_URL)
            log.info("public ping %s -> %d", PUBLIC_PING_URL, r.status_code)
    except Exception as exc:
        log.warning("public ping failed: %s", exc)


def main() -> None:
    if _is_placeholder(API_KEY) or _is_placeholder(MACHINE_ID):
        raise SystemExit(
            "Missing or placeholder INSTABOX_API_KEY / INSTABOX_MACHINE_ID in environment / .env"
        )

    log.info("instabox-keepalive started for machine=%s", MACHINE_ID)
    last_ping_at = 0.0
    last_logged_deadline = ""

    with httpx.Client(timeout=20) as client:
        while True:
            try:
                m = get_machine(client)
                state = m.get("state")
                ready = bool((m.get("runtime") or {}).get("ready"))
                max_min = int(m.get("maxRunMinutes") or 0)
                started = _parse_iso(m.get("runStartedAt"))

                if state != "running" or not ready:
                    log.warning("machine not ready (state=%s ready=%s), recovering...", state, ready)
                    renew_machine(client, m)
                    last_ping_at = time.monotonic()
                    continue

                if max_min > 0 and started:
                    cap_at = started + timedelta(minutes=max_min)
                    rem_s = (cap_at - datetime.now(timezone.utc)).total_seconds()
                    renew_at_local = (cap_at - timedelta(seconds=RENEW_BEFORE_SEC)).astimezone()
                    marker = renew_at_local.strftime("%Y-%m-%d %H:%M:%S")
                    if marker != last_logged_deadline:
                        log.info(
                            "runtime cap=%dm, remaining=%.1fm, next auto-renew at %s",
                            max_min,
                            rem_s / 60.0,
                            marker,
                        )
                        last_logged_deadline = marker

                    if rem_s <= RENEW_BEFORE_SEC:
                        log.info("remaining=%.1fs <= %ds, triggering renew", rem_s, RENEW_BEFORE_SEC)
                        renew_machine(client, m)
                        last_ping_at = time.monotonic()
                        continue

                now_mono = time.monotonic()
                if now_mono - last_ping_at >= PING_INTERVAL_SEC:
                    ensure_relay_started(client)
                    ping_public()
                    last_ping_at = now_mono

            except Exception as exc:
                log.error("loop error: %s", exc)

            time.sleep(CHECK_INTERVAL_SEC)


if __name__ == "__main__":
    main()
