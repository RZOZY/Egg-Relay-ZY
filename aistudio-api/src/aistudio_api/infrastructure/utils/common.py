"""Shared utility helpers."""

from __future__ import annotations

import base64
import contextlib
import json
import os
import time
from pathlib import Path


def atomic_write_text(
    path: Path | str,
    content: str,
    *,
    encoding: str = "utf-8",
    mode: int | None = None,
) -> None:
    """原子写入文本文件（写唯一临时文件后原子替换，防止写穿或损坏）。

    传入 ``mode`` 时（例如 0o600），临时文件以该权限创建并在替换前用
    ``os.chmod`` 兜底，适用于保存密码、密钥等敏感文件。
    """
    target_path = Path(path).resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_path.with_suffix(f"{target_path.suffix}.tmp.{os.getpid()}_{time.time_ns()}")
    try:
        if mode is None:
            tmp_path.write_text(content, encoding=encoding)
        else:
            flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
            fd = os.open(tmp_path, flags, mode)
            try:
                with os.fdopen(fd, "w", encoding=encoding) as handle:
                    fd = -1
                    handle.write(content)
            finally:
                if fd != -1:
                    with contextlib.suppress(OSError):
                        os.close(fd)
            with contextlib.suppress(OSError):
                os.chmod(tmp_path, mode)
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            with contextlib.suppress(OSError):
                tmp_path.unlink()
        raise


def atomic_write_json(
    path: Path | str,
    data: object,
    *,
    compact: bool = False,
    mode: int | None = None,
) -> None:
    """原子写入 JSON 文件（写唯一临时文件后原子替换，防止写穿或损坏）。"""
    serialized = (
        json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        if compact
        else json.dumps(data, ensure_ascii=False, indent=2)
    )
    atomic_write_text(path, serialized, mode=mode)


def extract_outer_json(raw: str) -> list[object]:
    stripped = raw.strip()
    if not stripped:
        return []

    if stripped.startswith(")]}'"):
        stripped = stripped[4:].lstrip()

    try:
        return [json.loads(stripped)]
    except json.JSONDecodeError:
        pass

    results = []
    for line in stripped.split("\n"):
        line = line.strip()
        if not line:
            continue
        try:
            results.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return results


def decode_base64_images(images: list[dict[str, object]]) -> list[dict[str, object]]:
    decoded = []
    for img in images:
        try:
            data = base64.b64decode(str(img["data"]))
            decoded.append(
                {
                    "mime": str(img.get("mime", "image/jpeg")),
                    "bytes": data,
                    "size": len(data),
                }
            )
        except Exception:
            pass
    return decoded


def mask_email(email: str | None) -> str:
    """对邮箱进行脱敏（如 user123@gmail.com -> u***3@gmail.com）。"""
    if not email or "@" not in email:
        return str(email or "")
    name, _, domain = email.partition("@")
    masked_name = name[0] + "***" if len(name) <= 2 else name[0] + "***" + name[-1]
    return f"{masked_name}@{domain}"
