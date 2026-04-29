from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import MemoryOut, MemorySearchIn, MemorySearchOut
from app.db import SessionLocal
from app.models.memory import MemoryItem
from app.rag.embeddings import get_embedder


router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("", response_model=list[MemoryOut])
def list_memory(db: Session = Depends(get_db)) -> list[MemoryOut]:
    items = db.execute(select(MemoryItem).order_by(MemoryItem.created_at.desc()).limit(50)).scalars().all()
    return [MemoryOut.model_validate(i, from_attributes=True) for i in items]


@router.post("/search", response_model=MemorySearchOut)
def search_memory(payload: MemorySearchIn, db: Session = Depends(get_db)) -> MemorySearchOut:
    embedder = get_embedder()
    qvec = embedder.embed_one(payload.query)
    stmt = (
        select(MemoryItem, MemoryItem.embedding.cosine_distance(qvec).label("dist"))
        .where(MemoryItem.embedding.is_not(None))
        .order_by("dist")
        .limit(payload.top_k)
    )
    rows = db.execute(stmt).all()
    hits = []
    for item, dist in rows:
        hits.append(
            {
                "id": item.id,
                "score": float(1.0 - (dist or 0.0)),
                "title": item.title,
                "content": item.content[:2000],
                "tags": item.tags,
            }
        )
    return MemorySearchOut(hits=hits)

