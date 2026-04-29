from __future__ import annotations

import json

from app.agents.types import Plan, Step
from app.llm.chat import get_chat_model


SYSTEM_PROMPT = """你是规划 Agent。你的任务是把用户的复杂目标拆解成可执行步骤。
要求：
- 输出 JSON（不要额外解释），结构为 { "steps": [ { "id": "...", "title": "...", "role": "retriever|executor|memory", "input": {...}, "depends_on": [...], "acceptance": [...] } ] }
- 步骤数量 3-8 个，尽量可复用、可验证
- 一般流程：检索证据 -> 生成结果 -> 复盘记忆
"""


def _fallback_plan(goal: str) -> Plan:
    steps = [
        Step(
            id="s1_retrieve",
            title="从知识库检索相关资料与证据片段",
            role="retriever",
            input={"query": goal, "top_k": 6},
            acceptance=["返回若干条可引用的证据片段"],
        ),
        Step(
            id="s2_execute",
            title="基于证据片段完成目标产出",
            role="executor",
            input={"style": "structured"},
            depends_on=["s1_retrieve"],
            acceptance=["输出结构化结果", "包含引用或证据来源提示"],
        ),
        Step(
            id="s3_memory",
            title="复盘沉淀为长期记忆（摘要/标签/可复用模板提示）",
            role="memory",
            input={},
            depends_on=["s2_execute"],
            acceptance=["写入记忆库，便于后续检索复用"],
        ),
    ]
    return Plan(goal=goal, steps=steps)


def make_plan(goal: str) -> Plan:
    model = get_chat_model()
    if model.is_mock():
        return _fallback_plan(goal)

    prompt = f"用户目标：\n{goal}\n\n请按要求输出 JSON。"
    raw = model.complete(
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
    )
    try:
        data = json.loads(raw)
        steps = []
        for s in data.get("steps", []):
            steps.append(
                Step(
                    id=str(s["id"]),
                    title=str(s["title"]),
                    role=str(s["role"]),
                    input=dict(s.get("input") or {}),
                    depends_on=list(s.get("depends_on") or []),
                    acceptance=list(s.get("acceptance") or []),
                )
            )
        if not steps:
            return _fallback_plan(goal)
        return Plan(goal=goal, steps=steps)
    except Exception:
        return _fallback_plan(goal)

