"""输出长度策略：把客户端的 max_tokens 小上限顶掉，让回复长度只受模型能力限制。

背景（实测）：SillyTavern 这类客户端默认把 max_tokens 设成 300~600，而 Gemini 3.x 的
思考 token 也吃这份预算，于是正文只剩几十字。用户要的是「不限制字数」，所以这里提供
一个代理侧的强制下限：

    AISTUDIO_MAX_OUTPUT_TOKENS=65536     # 默认值，等于 gemini-3.8-flash 自报的 outputTokenLimit
    AISTUDIO_MAX_OUTPUT_TOKENS=0         # 关闭该策略，完全听客户端的

规则：只有当客户端没设、设成 0/负数、或设得比策略值更小时，才把它抬到策略值；
客户端要得更大就保留客户端的值。纯文本模型才有意义，图片/TTS 模型不受影响。
"""

from __future__ import annotations

import json
import os
from typing import Any

from aistudio_api.infrastructure.utils.logger import get_logger

logger = get_logger("output_policy")

DEFAULT_MAX_OUTPUT_TOKENS = 65536


def enforced_max_output_tokens() -> int | None:
    raw = os.getenv("AISTUDIO_MAX_OUTPUT_TOKENS")
    if raw is None or not raw.strip():
        return DEFAULT_MAX_OUTPUT_TOKENS
    try:
        value = int(raw.strip())
    except ValueError:
        return DEFAULT_MAX_OUTPUT_TOKENS
    return value if value > 0 else None


_NON_TEXT_TOKENS = ("image", "imagen", "tts", "veo", "lyria")


def is_non_text_model(model: str | None) -> bool:
    if not model:
        return False
    lowered = model.lower()
    return any(token in lowered for token in _NON_TEXT_TOKENS)


def apply_output_policy(
    payload: dict[str, Any],
    *,
    model: str | None = None,
) -> tuple[dict[str, Any], int | None]:
    """把请求里的 maxOutputTokens 抬到策略下限。返回 (可能改写后的请求, 生效值)。"""
    if is_non_text_model(model):
        return payload, None

    policy = enforced_max_output_tokens()
    if policy is None:
        return payload, None

    gen = payload.get("generationConfig")
    if not isinstance(gen, dict):
        gen = {}
        payload = {**payload, "generationConfig": gen}

    current = gen.get("maxOutputTokens")
    if isinstance(current, bool):
        current = None
    if isinstance(current, int) and current > policy:
        return payload, current
    if current == policy:
        return payload, current
    gen["maxOutputTokens"] = policy
    logger.debug("输出长度策略: maxOutputTokens → %d（原值 %r）", policy, current)
    return payload, policy


def clamp_for_model(payload: dict[str, Any], model: str) -> dict[str, Any]:
    """图片 / TTS / 视频类模型不套用文本长度策略；文本模型套用策略。"""
    if is_non_text_model(model):
        return payload
    updated, _ = apply_output_policy(payload, model=model)
    return updated


def dump(payload: dict[str, Any]) -> str:  # pragma: no cover - 调试辅助
    return json.dumps(payload, ensure_ascii=False)[:400]
