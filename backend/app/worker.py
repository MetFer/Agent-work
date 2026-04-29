from __future__ import annotations

from celery import shared_task
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.events import emit_event
from app.models.task import Task
from app.orchestrator import run_orchestrator


def run_task_async(task_id: str) -> None:
    run_task.delay(task_id=task_id)


@shared_task(name="agent_workbench.run_task")
def run_task(task_id: str) -> None:
    db: Session = SessionLocal()
    try:
        task = db.get(Task, task_id)
        if not task:
            return
        task.status = "running"
        emit_event(db, task_id=task_id, type="task_started", payload={"task_id": task_id})
        db.commit()

        run_orchestrator(db, task=task)
        task.status = "succeeded"
        emit_event(db, task_id=task_id, type="task_finished", payload={"status": task.status})
        db.commit()
    except Exception as e:
        task = db.get(Task, task_id)
        if task:
            task.status = "failed"
            task.error = str(e)
            emit_event(db, task_id=task_id, type="task_failed", payload={"error": str(e)})
            db.commit()
        raise
    finally:
        db.close()
