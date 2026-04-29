from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import health, kb, memory, tasks, templates, tools


api_router = APIRouter()
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(templates.router, prefix="/templates", tags=["templates"])
api_router.include_router(kb.router, prefix="/kb", tags=["kb"])
api_router.include_router(tools.router, prefix="/tools", tags=["tools"])
api_router.include_router(memory.router, prefix="/memory", tags=["memory"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
