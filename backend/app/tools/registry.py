from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Literal

from sqlalchemy.orm import Session

from app.events import emit_event


Permission = Literal["readonly", "network", "write", "dangerous"]


@dataclass(frozen=True)
class ToolContext:
    db: Session
    task_id: str


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    permission: Permission
    handler: Callable[[ToolContext, dict], Any]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def list_tools(self) -> list[dict]:
        return [
            {"name": t.name, "description": t.description, "permission": t.permission}
            for t in self._tools.values()
        ]

    def call(self, ctx: ToolContext, *, name: str, params: dict) -> Any:
        if name not in self._tools:
            raise ValueError(f"unknown tool: {name}")
        tool = self._tools[name]

        emit_event(ctx.db, task_id=ctx.task_id, type="tool_called", payload={"name": name, "params": params})
        ctx.db.commit()

        started = time.time()
        try:
            result = tool.handler(ctx, params)
            elapsed_ms = int((time.time() - started) * 1000)
            emit_event(
                ctx.db,
                task_id=ctx.task_id,
                type="tool_result",
                payload={"name": name, "elapsed_ms": elapsed_ms, "result": result},
            )
            ctx.db.commit()
            return result
        except Exception as e:
            elapsed_ms = int((time.time() - started) * 1000)
            emit_event(
                ctx.db,
                task_id=ctx.task_id,
                type="tool_error",
                payload={"name": name, "elapsed_ms": elapsed_ms, "error": str(e)},
            )
            ctx.db.commit()
            raise


registry = ToolRegistry()
