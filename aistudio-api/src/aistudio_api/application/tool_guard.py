"""自定义工具调度保障：把 Gemini 的强制工具选择（toolConfig.mode=ANY）落到实调用。

背景（一手证据）：AI Studio 的 MakerSuite Wire 协议**没有**独立的工具控制字段，
上游网关项目的规范文档 `docs/WIRE_SPECIFICATION.md` §6.4 写得很明确：

    MakerSuite 协议无独立顶层工具控制字段，Gemini API 的 toolConfig 在网关层按语义映射：
    AUTO  保持 tools 原样下发
    NONE  置空 tools 为 null
    ANY   若配置 allowedFunctionNames，在网关层过滤候选工具列表

也就是说 `mode: ANY` 在本链路只能做到「只留下这些工具」，并不能像官方 Gemini API
那样从协议层强制模型必须调用。实测（gemini-3.8-flash）：只过滤工具列表时，模型对
「随便说点什么」仍然直接回正文，一个 functionCall 都没有。

本模块补的就是这一段：当调用方明确要求强制调用时，在请求里插一条前置指令，把
「必须调用」写进对话，从而在不支持该字段的协议上拿到等效效果。AUTO / NONE 完全不动。
"""

from __future__ import annotations

import json
from typing import Any

from aistudio_api.infrastructure.utils.logger import get_logger

logger = get_logger("tool_guard")

FORCE_TOOL_INSTRUCTION = (
    "本次回复必须通过工具调用完成。请立即调用 {names} 来满足上面的用户请求，"
    "参数按已声明的 schema 填写；不要改用纯文本直接作答，也不要只说明你打算调用。"
)

_AUTO_MODES = {"AUTO", "MODE_UNSPECIFIED", ""}


def _function_calling_config(request_payload: dict[str, Any]) -> dict[str, Any] | None:
    config = request_payload.get("toolConfig") or request_payload.get("tool_config")
    if not isinstance(config, dict):
        return None
    fcc = config.get("functionCallingConfig") or config.get("function_calling_config")
    return fcc if isinstance(fcc, dict) else None


def forced_tool_names(request_payload: dict[str, Any]) -> list[str]:
    """返回调用方要求强制调用的工具名；非强制模式返回空列表。"""
    fcc = _function_calling_config(request_payload)
    if not fcc:
        return []
    mode = str(fcc.get("mode", "")).strip().upper()
    if mode != "ANY":
        return []
    names = fcc.get("allowedFunctionNames") or fcc.get("allowed_function_names")
    if isinstance(names, list):
        return [str(n) for n in names if str(n).strip()]
    return []


def declares_forced_tool_choice(request_payload: dict[str, Any]) -> bool:
    """mode=ANY 但没有限定具体工具名（= 允许调用任意已声明工具）。"""
    fcc = _function_calling_config(request_payload)
    if not fcc:
        return False
    return str(fcc.get("mode", "")).strip().upper() == "ANY"


def _declared_tool_names(request_payload: dict[str, Any]) -> list[str]:
    names: list[str] = []
    tools = request_payload.get("tools")
    if not isinstance(tools, list):
        return names
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        decls = tool.get("functionDeclarations") or tool.get("function_declarations")
        if not isinstance(decls, list):
            continue
        for decl in decls:
            if isinstance(decl, dict) and isinstance(decl.get("name"), str):
                names.append(decl["name"])
    return names


def apply_forced_tool_hint(
    request_payload: dict[str, Any],
) -> tuple[dict[str, Any], str | None]:
    """mode=ANY 时在对话尾部插入强制调用指令。

    返回 (新请求, 插入了哪些工具名的说明或 None)。非 ANY、或已存在同一条指令时不改动，
    保证幂等（续写轮次会再次走到这里）。
    """
    if not declares_forced_tool_choice(request_payload):
        return request_payload, None

    names = forced_tool_names(request_payload) or _declared_tool_names(request_payload)
    if not names:
        return request_payload, None
    rendered = "、".join(names) if len(names) > 1 else names[0]
    instruction = FORCE_TOOL_INSTRUCTION.format(names=rendered)

    contents = request_payload.get("contents")
    if not isinstance(contents, list) or not contents:
        return request_payload, None
    last = contents[-1]
    if isinstance(last, dict):
        parts = last.get("parts")
        if isinstance(parts, list):
            for part in parts:
                if isinstance(part, dict) and part.get("text") == instruction:
                    return request_payload, None

    extended = json.loads(json.dumps(request_payload))
    extended["contents"].append({"role": "user", "parts": [{"text": instruction}]})
    logger.info("强制工具调用: mode=ANY，已注入调用指令 tools=%s", rendered)
    return extended, rendered
