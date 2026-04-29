from __future__ import annotations

from dataclasses import asdict

from sqlalchemy.orm import Session

from app.agents.executor import execute
from app.agents.memory import store_memory
from app.agents.planner import make_plan
from app.agents.retriever import retrieve
from app.agents.types import Plan
from app.events import emit_event
from app.models.task import Task


def run_orchestrator(db: Session, *, task: Task) -> dict:
    goal = task.goal
    emit_event(db, task_id=task.id, type="planner_started", payload={})

    plan: Plan = make_plan(goal)
    plan_json = plan.to_json()
    task.plan_json = plan_json
    emit_event(db, task_id=task.id, type="plan_created", payload=plan_json)
    db.commit()

    step_outputs: dict[str, dict] = {}

    for step in plan.steps:
        emit_event(db, task_id=task.id, type="step_started", payload={"step": asdict(step)})
        db.commit()

        if step.role == "retriever":
            out = retrieve(
                db,
                task_id=task.id,
                query=str(step.input.get("query") or goal),
                top_k=int(step.input.get("top_k") or 6),
            )
        elif step.role == "executor":
            evidence = None
            # Prefer explicit dependencies, else use latest retriever output.
            for dep_id in step.depends_on:
                dep_out = step_outputs.get(dep_id) or {}
                if "hits" in dep_out:
                    evidence = dep_out.get("hits")
                    break
            if evidence is None:
                for prev_step in reversed(plan.steps):
                    if prev_step.id == step.id:
                        break
                    prev_out = step_outputs.get(prev_step.id) or {}
                    if "hits" in prev_out:
                        evidence = prev_out.get("hits")
                        break
            out = execute(goal=goal, evidence_hits=evidence, style=str(step.input.get("style") or "structured"))
        elif step.role == "memory":
            content = ""
            for dep_id in step.depends_on:
                dep_out = step_outputs.get(dep_id) or {}
                if "content" in dep_out:
                    content = str(dep_out.get("content") or "")
                    break
            if not content:
                for prev_step in reversed(plan.steps):
                    if prev_step.id == step.id:
                        break
                    prev_out = step_outputs.get(prev_step.id) or {}
                    if "content" in prev_out:
                        content = str(prev_out.get("content") or "")
                        break
            mem_id = store_memory(
                db,
                namespace="default",
                title=task.title,
                content=content[:8000],
                tags={"task_id": task.id, "type": "task_summary"},
            )
            out = {"memory_id": mem_id}
        else:
            out = {"error": f"unknown role: {step.role}"}

        step_outputs[step.id] = out
        emit_event(db, task_id=task.id, type="step_finished", payload={"step_id": step.id, "output": out})
        db.commit()

    final = {"content": "", "citations": []}
    for s in reversed(plan.steps):
        out = step_outputs.get(s.id) or {}
        if "content" in out:
            final = out
            break
    task.result_json = {"final": final, "steps": step_outputs}
    emit_event(db, task_id=task.id, type="final", payload=task.result_json)
    db.commit()
    return task.result_json

