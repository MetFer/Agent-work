from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


AgentRole = Literal["planner", "retriever", "executor", "memory"]


@dataclass
class Step:
    id: str
    title: str
    role: AgentRole
    input: dict = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)
    acceptance: list[str] = field(default_factory=list)


@dataclass
class Plan:
    goal: str
    steps: list[Step]

    def to_json(self) -> dict:
        return {
            "goal": self.goal,
            "steps": [
                {
                    "id": s.id,
                    "title": s.title,
                    "role": s.role,
                    "input": s.input,
                    "depends_on": s.depends_on,
                    "acceptance": s.acceptance,
                }
                for s in self.steps
            ],
        }
