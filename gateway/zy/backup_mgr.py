"""One-click painless VPS migration archive export/import (Altare -> GitHub Student VPS)."""

from __future__ import annotations

import io
import json
import shutil
import tarfile
import tempfile
import time
from pathlib import Path
from typing import Any

from .db import ZyStore, get_data_dir

_REPO_ROOT = Path(__file__).resolve().parents[2]


def export_migration_tar_bytes(store: ZyStore) -> bytes:
    """Create a consistent, self-contained .tar.gz containing all persistent Egg-Relay-ZY state."""
    data_dir = get_data_dir()
    buf = io.BytesIO()

    with tempfile.TemporaryDirectory(prefix="egg_mig_") as tmp:
        stage = Path(tmp)
        # 1. Online consistent SQLite hot backup
        db_dst = stage / "gateway" / "egg_relay.db"
        store.hot_backup(db_dst)

        # 2. Portal secret & gateway cache metadata
        portal_sec = data_dir / "gateway" / ".portal_secret"
        if portal_sec.is_file():
            shutil.copy2(portal_sec, stage / "gateway" / ".portal_secret")

        # 3. Upstream aistudio-api data (Google account cookies, config.yaml, rotator state)
        for src_candidate in (data_dir / "aistudio", _REPO_ROOT / "aistudio-api" / "data"):
            if src_candidate.is_dir():
                dst_ai = stage / "aistudio"
                if not dst_ai.exists():
                    shutil.copytree(
                        src_candidate,
                        dst_ai,
                        ignore=shutil.ignore_patterns("*.log", "*.tmp", "__pycache__"),
                    )

        # 4. Mihomo local subscription config & controller secret
        mi_src = data_dir / "mihomo"
        if mi_src.is_dir():
            shutil.copytree(
                mi_src,
                stage / "mihomo",
                ignore=shutil.ignore_patterns("*.log", "*.tmp", "cache.db"),
            )

        # 5. Migration manifest
        manifest = {
            "format": "egg-relay-zy-migration-v1",
            "created_at": time.time(),
            "created_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "includes": ["gateway/egg_relay.db", "aistudio/", "mihomo/"],
        }
        (stage / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        with tarfile.open(fileobj=buf, mode="w:gz") as tf:
            for item in sorted(stage.rglob("*")):
                if item.is_file():
                    arcname = item.relative_to(stage).as_posix()
                    tf.add(item, arcname=arcname, recursive=False)

    return buf.getvalue()


def import_migration_tar_bytes(raw_bytes: bytes) -> dict[str, Any]:
    """Safely validate and extract a migration .tar.gz archive into the local data directory."""
    data_dir = get_data_dir()
    data_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []

    with tarfile.open(fileobj=io.BytesIO(raw_bytes), mode="r:gz") as tf:
        members = tf.getmembers()
        for m in members:
            # Strict path traversal protection
            p = Path(m.name)
            if p.is_absolute() or ".." in p.parts or m.issym() or m.islnk():
                raise ValueError(f"非法归档路径，已拒绝导入: {m.name}")
        for m in members:
            if not m.isfile():
                continue
            rel = Path(m.name)
            if rel.name == "manifest.json":
                continue
            target = data_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            src_f = tf.extractfile(m)
            if src_f is None:
                continue
            tmp_target = target.with_suffix(target.suffix + ".importing")
            tmp_target.write_bytes(src_f.read())
            tmp_target.replace(target)
            extracted.append(rel.as_posix())

            # Keep aistudio-api/data mirrored if native layout uses it
            if rel.parts and rel.parts[0] == "aistudio":
                mirror = _REPO_ROOT / "aistudio-api" / "data" / Path(*rel.parts[1:])
                mirror.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, mirror)

    return {"ok": True, "extracted_files": len(extracted), "files": extracted[:50]}
