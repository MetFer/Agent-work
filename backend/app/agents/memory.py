from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.memory import MemoryItem
from app.rag.embeddings import get_embedder


def store_memory(db: Session, *, namespace: str, title: str, content: str, tags: dict | None = None) -> str:
    tags = tags or {}
    embedder = get_embedder()
    emb = embedder.embed_one(content)
    item = MemoryItem(namespace=namespace, title=title, content=content, tags=tags, embedding=emb)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item.id

