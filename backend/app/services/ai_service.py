"""大模型对话服务。driver = mock | dashscope(Qwen) | openai。

1mock 模式不依赖任何外部服务，基于规则 + 传入的检索上下文生成可读回答，
方便先把完整产品流程跑通。配置好 API key 并切换 driver 即可换真实大模型。
"""
from __future__ import annotations

from typing import List, Optional

from app.core.config import settings

SYSTEM_PROMPT = (
    "你是一个专业、严谨的医疗AI助手。基于提供的知识库资料回答用户问题，"
    "给出清晰的分析和建议，并提醒用户最终诊断需由执业医师确认。"
)


def chat(
    messages: List[dict],
    context: Optional[str] = None,
    system: Optional[str] = None,
) -> str:
    """messages: [{"role": "user"/"assistant", "content": ...}]"""
    system = system or SYSTEM_PROMPT
    if context:
        system = f"{system}\n\n参考资料：\n{context}"

    driver = settings.ai_driver
    if driver == "dashscope" and settings.dashscope_api_key:
        try:
            return _dashscope_chat(messages, system)
        except Exception as e:
            return f"[AI服务暂时不可用，已降级为本地回答] \n\n{_mock_chat(messages, context)}（错误：{e}）"
    if driver == "openai" and settings.openai_api_key:
        try:
            return _openai_chat(messages, system)
        except Exception as e:
            return f"[AI服务暂时不可用，已降级为本地回答]\n\n{_mock_chat(messages, context)}（错误：{e}）"
    return _mock_chat(messages, context)


def _last_user(messages: List[dict]) -> str:
    for m in reversed(messages):
        if m.get("role") == "user":
            return m.get("content", "")
    return ""


def _mock_chat(messages: List[dict], context: Optional[str]) -> str:
    question = _last_user(messages)
    parts = [
        "【AI助手（演示模式）回复】",
        f"您的问题：{question}",
        "",
    ]
    if context:
        parts += [
            "根据知识库检索到的相关资料，分析如下：",
            "",
            context.strip()[:600],
            "",
            "综合建议：以上为基于现有资料的参考分析，建议结合实际检查结果，"
            "并由执业医师做出最终诊断与治疗决策。",
        ]
    else:
        parts += [
            "目前为本地演示模式（未配置真实大模型 API Key）。",
            "已根据规则给出通用建议：请描述更详细的症状（部位、持续时间、伴随表现），"
            "以便获得更有针对性的分析。如症状严重请及时线下就医。",
        ]
    parts += ["", "⚠️ 本回答由AI生成，不能替代专业医疗诊断。"]
    return "\n".join(parts)


def _dashscope_chat(messages: List[dict], system: str) -> str:  # pragma: no cover
    import dashscope

    dashscope.api_key = settings.dashscope_api_key
    full = [{"role": "system", "content": system}] + messages
    resp = dashscope.Generation.call(
        model=settings.qwen_model,
        messages=full,
        result_format="message",
    )
    return resp.output.choices[0].message.content


def _openai_chat(messages: List[dict], system: str) -> str:  # pragma: no cover
    from openai import OpenAI

    client = OpenAI(
        api_key=settings.openai_api_key, base_url=settings.openai_base_url
    )
    full = [{"role": "system", "content": system}] + messages
    resp = client.chat.completions.create(
        model=settings.openai_model, messages=full
    )
    return resp.choices[0].message.content
