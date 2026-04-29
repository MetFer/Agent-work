from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.kb import KnowledgeChunk
from app.rag.embeddings import get_embedder


def search_kb(db: Session, *, query: str, top_k: int = 5) -> list[dict]:
    embedder = get_embedder()
    qvec = embedder.embed_one(query)

    # cosine_distance: smaller is closer. We'll convert to score = 1 - dist.
    stmt = (
        select(KnowledgeChunk, KnowledgeChunk.embedding.cosine_distance(qvec).label("dist"))
        .where(KnowledgeChunk.embedding.is_not(None))
        .order_by("dist")
        .limit(top_k)
    )
    rows = db.execute(stmt).all()

    hits: list[dict] = []
    for chunk, dist in rows:
        score = float(1.0 - (dist or 0.0))
        hits.append(
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "score": score,
                "content": chunk.content[:2000],
                "meta": chunk.meta,
            }
        )
    return hits
