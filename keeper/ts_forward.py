"""User-space TCP forwarder from Tailscale IP to local upstream port."""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)
    load_dotenv(override=False)
except ImportError:
    pass


def _detect_tailscale_ip() -> str:
    candidates = []
    found = shutil.which("tailscale")
    if found:
        candidates.append(found)
    if os.name == "nt":
        win_ts = r"C:\Program Files\Tailscale\tailscale.exe"
        if os.path.isfile(win_ts) and win_ts not in candidates:
            candidates.append(win_ts)
    for exe in candidates:
        try:
            proc = subprocess.run(
                [exe, "ip", "-4"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode == 0:
                for line in (proc.stdout or "").splitlines():
                    ip = line.strip()
                    if ip:
                        return ip
        except Exception:
            pass
    return ""


def _resolve_listen_host() -> str:
    raw = os.getenv("TS_FORWARD_HOST", "auto").strip()
    if raw == "100.x.y.z":
        raise SystemExit(
            "请先修改 .env 中的 TS_FORWARD_HOST=100.x.y.z（可设为 auto 自动探测本机 Tailscale IP）。"
        )
    if not raw or raw.lower() == "auto":
        detected = _detect_tailscale_ip()
        if detected:
            return detected
        print(
            "[ts_forward] 未检测到运行中的 Tailscale IPv4，回退绑定 127.0.0.1",
            file=sys.stderr,
            flush=True,
        )
        return "127.0.0.1"
    return raw


LISTEN_HOST = _resolve_listen_host()
LISTEN_PORT = int(os.getenv("TS_FORWARD_PORT", "8080"))
TARGET_HOST = os.getenv("TS_TARGET_HOST", "127.0.0.1").strip()
TARGET_PORT = int(os.getenv("TS_TARGET_PORT", "8080"))


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def _handle(client_reader: asyncio.StreamReader, client_writer: asyncio.StreamWriter) -> None:
    try:
        up_reader, up_writer = await asyncio.open_connection(TARGET_HOST, TARGET_PORT)
    except Exception:
        client_writer.close()
        return
    await asyncio.gather(
        _pipe(client_reader, up_writer),
        _pipe(up_reader, client_writer),
        return_exceptions=True,
    )


async def main() -> None:
    server = await asyncio.start_server(_handle, LISTEN_HOST, LISTEN_PORT)
    print(
        f"[ts_forward] listening on {LISTEN_HOST}:{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}",
        flush=True,
    )
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
