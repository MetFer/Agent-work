from __future__ import annotations

from sqlalchemy.orm import Session

from app.tools.registry import ToolContext, registry


def retrieve(db: Session, *, task_id: str, query: str, top_k: int = 6) -> dict:
    ctx = ToolContext(db=db, task_id=task_id)
    return registry.call(ctx, name="kb_search", params={"query": query, "top_k": top_k})

