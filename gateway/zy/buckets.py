"""Model normalization and quota bucket classification (default: 4C / 4N / 4H)."""

from __future__ import annotations

import re
from typing import Any

DEFAULT_MODEL_BUCKETS: list[dict[str, Any]] = [
    {
        "id": "4C",
        "display_name": "4C · Gemini 4 Carbon (Ultra)",
        "match_patterns": ["carbon", "4c", "4-c", "gemini-4-carbon"],
        "default_daily_limit": 25,
        "enabled": True,
        "sort_order": 10,
    },
    {
        "id": "4N",
        "display_name": "4N · Gemini 4 Neon (Pro+)",
        "match_patterns": ["neon", "4n", "4-n", "gemini-4-neon"],
        "default_daily_limit": 25,
        "enabled": True,
        "sort_order": 20,
    },
    {
        "id": "4H",
        "display_name": "4H · Gemini 4 Hydrogen (Free+)",
        "match_patterns": ["hydrogen", "4h", "4-h", "gemini-4-hydrogen"],
        "default_daily_limit": 25,
        "enabled": True,
        "sort_order": 30,
    },
    {
        "id": "3.1-Pro",
        "display_name": "Gemini 3.1 Pro (Pro+)",
        "match_patterns": ["3.1-pro", "3-pro-preview", "pro-latest"],
        "default_daily_limit": 25,
        "enabled": True,
        "sort_order": 40,
    },
    {
        "id": "3.8-Flash",
        "display_name": "Gemini 3.8 / 3.6 / 3 Flash",
        "match_patterns": ["3.8-flash", "3.7-flash", "3.6-flash", "3-flash-preview", "flash-latest"],
        "default_daily_limit": 50,
        "enabled": True,
        "sort_order": 50,
    },
    {
        "id": "Flash-Lite",
        "display_name": "Gemini 3.5 / 3.1 Flash Lite",
        "match_patterns": ["flash-lite", "3.5-flash-lite", "3.1-flash-lite"],
        "default_daily_limit": 50,
        "enabled": True,
        "sort_order": 60,
    },
    {
        "id": "Image",
        "display_name": "Nano Banana 生图 (Pro+)",
        "match_patterns": ["nano-banana", "flash-image", "pro-image", "imagen"],
        "default_daily_limit": 10,
        "enabled": True,
        "sort_order": 70,
    },
    {
        "id": "Gemma",
        "display_name": "Gemma 4 开源模型 (Free+)",
        "match_patterns": ["gemma-"],
        "default_daily_limit": 50,
        "enabled": True,
        "sort_order": 80,
    },
]

_THINKING_SUFFIX_RE = re.compile(r"-(minimal|low|medium|high|xhigh)$", re.IGNORECASE)
_STRIP_PREFIXES = ("models/", "pg-", "流式扛截断-", "抗截断-")
_STRIP_SUFFIXES = ("-缓存",)


def normalize_base_model(model: str | None) -> str:
    """Normalize a model ID by stripping protocol/gateway prefixes & thinking suffixes."""
    text = str(model or "").strip()
    if not text:
        return ""
    changed = True
    while changed:
        changed = False
        lower = text.lower()
        for prefix in _STRIP_PREFIXES:
            if lower.startswith(prefix.lower()):
                text = text[len(prefix):]
                changed = True
                break
        for suffix in _STRIP_SUFFIXES:
            if text.endswith(suffix):
                text = text[: -len(suffix)]
                changed = True
                break
    text = _THINKING_SUFFIX_RE.sub("", text)
    return text.strip().lower()


def resolve_bucket(model: str | None, buckets: list[dict[str, Any]] | None = None) -> str:
    """Resolve a model name to its configured quota bucket ID (e.g. 4C / 4N / 4H / other)."""
    norm = normalize_base_model(model)
    if not norm:
        return "other"
    active_buckets = buckets if buckets is not None else DEFAULT_MODEL_BUCKETS
    ordered = sorted(
        [b for b in active_buckets if b.get("enabled", True)],
        key=lambda b: (int(b.get("sort_order", 100)), str(b.get("id", ""))),
    )
    # Pass 1: exact match against bucket id or any pattern
    for bucket in ordered:
        bid = str(bucket.get("id") or "").strip()
        if not bid:
            continue
        if norm == bid.lower():
            return bid
        patterns = [str(p).strip().lower() for p in (bucket.get("match_patterns") or []) if str(p).strip()]
        if norm in patterns:
            return bid
    # Pass 2: longest substring match (more specific patterns like 'flash-lite' or 'flash-image' win)
    best_bid = ""
    best_len = -1
    for bucket in ordered:
        bid = str(bucket.get("id") or "").strip()
        if not bid:
            continue
        patterns = [str(p).strip().lower() for p in (bucket.get("match_patterns") or []) if str(p).strip()]
        for pat in patterns:
            if pat in norm and len(pat) > best_len:
                best_len = len(pat)
                best_bid = bid
    if best_bid:
        return best_bid
    return "other"


def is_model_allowed(model: str | None, allowed_models: list[str] | None, buckets: list[dict[str, Any]] | None = None) -> bool:
    """Check whether a requested model is permitted by a key/tier whitelist.

    Empty whitelist means all models are permitted. Entries may match either:
      - normalized base model ID (automatically covers thinking-level variants)
      - bucket ID (e.g. '4C', '4N', '4H')
      - prefix wildcard ending in '*'
    """
    if not allowed_models:
        return True
    norm = normalize_base_model(model)
    if not norm:
        return True
    bucket_id = resolve_bucket(norm, buckets).lower()
    for entry in allowed_models:
        raw = str(entry or "").strip().lower()
        if not raw:
            continue
        if raw in ("*", "all"):
            return True
        if raw.endswith("*") and norm.startswith(raw[:-1]):
            return True
        if normalize_base_model(raw) == norm or raw == bucket_id:
            return True
    return False
