from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.api.schemas import KBIngestOut, KBIngestSync, KBIngestWeb, KBSearchIn, KBSearchOut
from app.db import SessionLocal
from app.rag.ingest import ingest_sync_folder, ingest_upload_file, ingest_web_url
from app.rag.search import search_kb


router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/ingest/web", response_model=KBIngestOut)
def ingest_web(payload: KBIngestWeb, db: Session = Depends(get_db)) -> KBIngestOut:
    doc_id, chunks = ingest_web_url(db=db, url=payload.url, title=payload.title)
    return KBIngestOut(document_id=doc_id, chunks=chunks)


@router.post("/ingest/upload", response_model=KBIngestOut)
async def ingest_upload(file: UploadFile = File(...), db: Session = Depends(get_db)) -> KBIngestOut:
    doc_id, chunks = await ingest_upload_file(db=db, upload=file)
    return KBIngestOut(document_id=doc_id, chunks=chunks)


@router.post("/ingest/sync", response_model=dict)
def ingest_sync(payload: KBIngestSync, db: Session = Depends(get_db)) -> dict:
    docs, chunks = ingest_sync_folder(db=db, path=payload.path, recursive=payload.recursive)
    return {"documents": docs, "chunks": chunks}


@router.post("/search", response_model=KBSearchOut)
def kb_search(payload: KBSearchIn, db: Session = Depends(get_db)) -> KBSearchOut:
    hits = search_kb(db=db, query=payload.query, top_k=payload.top_k)
    return KBSearchOut(hits=hits)
