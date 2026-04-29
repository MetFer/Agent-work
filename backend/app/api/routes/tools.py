from __future__ import annotations

from fastapi import APIRouter

from app.tools.registry import registry


router = APIRouter()


@router.get("")
def list_tools() -> list[dict]:
    return registry.list_tools()

