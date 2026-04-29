from __future__ import annotations

import io
import os
from typing import Tuple

import httpx
from bs4 import BeautifulSoup
from fastapi import UploadFile
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models.kb import KnowledgeChunk, KnowledgeDocument
from app.rag.chunking import chunk_text
from app.rag.embeddings import get_embedder
from app.settings import settings


def _extract_text_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n")


def _extract_text_from_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def _extract_text_from_docx(data: bytes) -> str:
    from docx import Document  # lazy import

    doc = Document(io.BytesIO(data))
    return "\n".join([p.text for p in doc.paragraphs])


def _extract_text_from_bytes(filename: str, data: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return _extract_text_from_pdf(data)
    if lower.endswith(".docx"):
        return _extract_text_from_docx(data)
    # assume text-like
    return data.decode("utf-8", errors="ignore")


def ingest_web_url(db: Session, *, url: str, title: str | None = None) -> Tuple[str, int]:
    timeout = settings.web_fetch_timeout_s
    headers = {"User-Agent": settings.user_agent}
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
        resp = client.get(url)
        resp.raise_for_status()
        html = resp.text

    text = _extract_text_from_html(html)
    chunks = chunk_text(text)
    doc = KnowledgeDocument(source_type="web", source_id=url, title=title or url, meta={"url": url})
    db.add(doc)
    db.flush()

    embedder = get_embedder()
    for idx, ch in enumerate(chunks):
        emb = embedder.embed_one(ch)
        db.add(
            KnowledgeChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=ch,
                meta={"source_type": "web", "url": url, "title": title or url},
                embedding=emb,
            )
        )
    db.commit()
    return doc.id, len(chunks)


async def ingest_upload_file(db: Session, *, upload: UploadFile) -> Tuple[str, int]:
    filename = upload.filename or "upload"
    data = await upload.read()
    text = _extract_text_from_bytes(filename, data)
    chunks = chunk_text(text)

    doc = KnowledgeDocument(
        source_type="upload",
        source_id=filename,
        title=filename,
        meta={"filename": filename, "content_type": upload.content_type},
    )
    db.add(doc)
    db.flush()

    embedder = get_embedder()
    for idx, ch in enumerate(chunks):
        emb = embedder.embed_one(ch)
        db.add(
            KnowledgeChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=ch,
                meta={"source_type": "upload", "filename": filename},
                embedding=emb,
            )
        )

    db.commit()
    return doc.id, len(chunks)


def ingest_sync_source(db: Session, *, source: str) -> Tuple[int, int]:
    # Placeholder for the later "sync folder/object storage" todo.
    # Returns (documents, chunks)
    _ = db
    _ = source
    return 0, 0


def ingest_sync_folder(db: Session, *, path: str, recursive: bool = True) -> Tuple[int, int]:
    embedder = get_embedder()
    docs = 0
    chunks_total = 0

    if recursive:
        walker = os.walk(path)
    else:
        walker = [(path, [], os.listdir(path))]

    for root, _dirs, files in walker:
        for fn in files:
            full = os.path.join(root, fn)
            if not os.path.isfile(full):
                continue
            # Skip hidden/very large files for MVP safety
            if os.path.getsize(full) > 20 * 1024 * 1024:
                continue

            existing = (
                db.query(KnowledgeDocument)
                .filter(KnowledgeDocument.source_type == "sync", KnowledgeDocument.source_id == full)
                .first()
            )
            if existing:
                continue

            with open(full, "rb") as f:
                data = f.read()
            text = _extract_text_from_bytes(full, data)
            chunks = chunk_text(text)
            if not chunks:
                continue

            doc = KnowledgeDocument(source_type="sync", source_id=full, title=os.path.basename(full), meta={"path": full})
            db.add(doc)
            db.flush()

            for idx, ch in enumerate(chunks):
                emb = embedder.embed_one(ch)
                db.add(
                    KnowledgeChunk(
                        document_id=doc.id,
                        chunk_index=idx,
                        content=ch,
                        meta={"source_type": "sync", "path": full},
                        embedding=emb,
                    )
                )
            docs += 1
            chunks_total += len(chunks)

    db.commit()
    return docs, chunks_total
