from __future__ import annotations

from app.llm.chat import get_chat_model


SYSTEM_PROMPT = """你是执行 Agent。请基于给定目标与证据片段完成产出。
要求：
- 输出尽量结构化（标题/要点/步骤/示例）
- 如果提供了证据片段，请在结尾给出“引用”小节，列出引用条目（简短即可）
"""


def execute(*, goal: str, evidence_hits: list[dict] | None = None, style: str = "structured") -> dict:
    model = get_chat_model()
    evidence_hits = evidence_hits or []

    if model.is_mock():
        return {
            "content": f"(mock)\n目标：{goal}\n证据条数：{len(evidence_hits)}\n\n提示：请配置真实 LLM 以生成高质量结果。",
            "citations": [{"meta": h.get("meta", {}), "score": h.get("score")} for h in evidence_hits[:5]],
        }

    evidence_block = "\n\n".join(
        [
            f"[{i+1}] score={h.get('score')}\n{(h.get('content') or '')[:1200]}"
            for i, h in enumerate(evidence_hits[:8])
        ]
    )
    user_prompt = f"""目标：\n{goal}\n\n证据片段（可引用）：\n{evidence_block or '(无)'}\n\n输出风格：{style}\n"""

    content = model.complete(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
    )

    citations = [{"meta": h.get("meta", {}), "score": h.get("score")} for h in evidence_hits[:8]]
    return {"content": content, "citations": citations}

