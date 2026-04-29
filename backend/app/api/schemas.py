from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    goal: str = Field(min_length=1)
    template_id: str | None = None


class TaskOut(BaseModel):
    id: str
    title: str
    goal: str
    status: str
    error: str | None
    plan_json: dict | None
    result_json: dict | None
    created_at: datetime
    updated_at: datetime


class TaskEventOut(BaseModel):
    id: str
    task_id: str
    seq: int
    type: str
    payload: dict
    created_at: datetime


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    template_json: dict = Field(default_factory=dict)


class TemplateOut(BaseModel):
    id: str
    name: str
    description: str
    template_json: dict
    created_at: datetime
    updated_at: datetime


class KBIngestWeb(BaseModel):
    url: str = Field(min_length=5)
    title: str | None = None


class KBIngestSync(BaseModel):
    path: str = Field(min_length=1, description="Folder path inside backend container")
    recursive: bool = True


class KBIngestOut(BaseModel):
    document_id: str
    chunks: int


class KBSearchIn(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class KBSearchHit(BaseModel):
    chunk_id: str
    document_id: str
    score: float
    content: str
    meta: dict


class KBSearchOut(BaseModel):
    hits: list[KBSearchHit]


class MemoryOut(BaseModel):
    id: str
    namespace: str
    title: str
    content: str
    tags: dict
    created_at: datetime


class MemorySearchIn(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class MemorySearchHit(BaseModel):
    id: str
    score: float
    title: str
    content: str
    tags: dict


class MemorySearchOut(BaseModel):
    hits: list[MemorySearchHit]
