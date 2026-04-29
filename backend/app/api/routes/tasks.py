from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import TaskCreate, TaskEventOut, TaskOut
from app.db import SessionLocal
from app.models.event import TaskEvent
from app.models.task import Task
from app.models.template import TaskTemplate
from app.worker import run_task_async


router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("", response_model=TaskOut)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)) -> TaskOut:
    title = payload.title
    goal = payload.goal
    if payload.template_id:
        tpl = db.get(TaskTemplate, payload.template_id)
        if tpl and isinstance(tpl.template_json, dict):
            tj = tpl.template_json
            title = str(tj.get("title") or title)
            if tj.get("goal"):
                goal = str(tj["goal"])
            if tj.get("goal_prefix"):
                goal = f"{tj['goal_prefix']}\n\n{goal}"
    task = Task(title=title, goal=goal, status="created")
    db.add(task)
    db.commit()
    db.refresh(task)

    run_task_async(task_id=task.id)
    return TaskOut.model_validate(task, from_attributes=True)


@router.get("", response_model=list[TaskOut])
def list_tasks(db: Session = Depends(get_db)) -> list[TaskOut]:
    tasks = db.execute(select(Task).order_by(Task.created_at.desc())).scalars().all()
    return [TaskOut.model_validate(t, from_attributes=True) for t in tasks]


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: str, db: Session = Depends(get_db)) -> TaskOut:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    return TaskOut.model_validate(task, from_attributes=True)


@router.get("/{task_id}/events", response_model=list[TaskEventOut])
def get_task_events(task_id: str, db: Session = Depends(get_db)) -> list[TaskEventOut]:
    events = (
        db.execute(select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.seq.asc()))
        .scalars()
        .all()
    )
    return [TaskEventOut.model_validate(e, from_attributes=True) for e in events]
