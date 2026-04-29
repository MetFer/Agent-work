from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.event import TaskEvent


def emit_event(db: Session, task_id: str, type: str, payload: dict) -> TaskEvent:
    next_seq = db.execute(select(func.coalesce(func.max(TaskEvent.seq), 0) + 1).where(TaskEvent.task_id == task_id)).scalar_one()
    evt = TaskEvent(task_id=task_id, seq=int(next_seq), type=type, payload=payload)
    db.add(evt)
    db.flush()
    return evt
