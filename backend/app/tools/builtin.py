from __future__ import annotations

import base64
import io
import re
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from app.rag.search import search_kb
from app.settings import settings
from app.tools.registry import Tool, ToolContext, registry


def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text("\n")


def tool_kb_search(ctx: ToolContext, params: dict) -> dict:
    query = str(params.get("query") or "")
    top_k = int(params.get("top_k") or 5)
    hits = search_kb(db=ctx.db, query=query, top_k=top_k)
    return {"hits": hits}


def tool_web_fetch(ctx: ToolContext, params: dict) -> dict:
    url = str(params.get("url") or "")
    timeout = settings.web_fetch_timeout_s
    headers = {"User-Agent": settings.user_agent}
    with httpx.Client(timeout=timeout, follow_redirects=True, headers=headers) as client:
        resp = client.get(url)
        resp.raise_for_status()
        text = resp.text
        content_type = resp.headers.get("content-type", "")
    if "text/html" in content_type:
        text = _html_to_text(text)
    return {"url": url, "content_type": content_type, "text": text[:200000]}


def tool_web_search(ctx: ToolContext, params: dict) -> dict:
    _ = ctx
    query = str(params.get("query") or "")
    top_k = int(params.get("top_k") or 5)
    url = "https://duckduckgo.com/html/?q=" + quote_plus(query)
    headers = {"User-Agent": settings.user_agent}
    with httpx.Client(timeout=settings.web_fetch_timeout_s, follow_redirects=True, headers=headers) as client:
        resp = client.get(url)
        resp.raise_for_status()
        html = resp.text

    soup = BeautifulSoup(html, "html.parser")
    results = []
    for a in soup.select("a.result__a"):
        href = a.get("href") or ""
        title = a.get_text(" ", strip=True)
        if not href or not title:
            continue
        results.append({"title": title, "url": href})
        if len(results) >= top_k:
            break
    return {"query": query, "results": results}


def tool_extract_text(ctx: ToolContext, params: dict) -> dict:
    _ = ctx
    filename = str(params.get("filename") or "file")
    content_b64 = str(params.get("content_b64") or "")
    raw = base64.b64decode(content_b64.encode("utf-8"), validate=False)
    lower = filename.lower()
    if lower.endswith(".pdf"):
        from pypdf import PdfReader

        import io as _io

        reader = PdfReader(_io.BytesIO(raw))
        text = "\n".join([(p.extract_text() or "") for p in reader.pages])
    elif lower.endswith(".docx"):
        from docx import Document

        doc = Document(io.BytesIO(raw))
        text = "\n".join([p.text for p in doc.paragraphs])
    else:
        text = raw.decode("utf-8", errors="ignore")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return {"filename": filename, "text": text[:300000]}


def init_builtin_tools() -> None:
    # Register once. In dev autoreload, repeated registration can happen; ignore safely.
    for tool in [
        Tool(
            name="kb_search",
            description="Search chunks from private knowledge base (pgvector).",
            permission="readonly",
            handler=tool_kb_search,
        ),
        Tool(
            name="web_fetch",
            description="Fetch a web URL and extract text (basic HTML cleanup).",
            permission="network",
            handler=tool_web_fetch,
        ),
        Tool(
            name="web_search",
            description="Search the web and return result list (DuckDuckGo HTML).",
            permission="network",
            handler=tool_web_search,
        ),
        Tool(
            name="extract_text",
            description="Extract text from a document payload (base64 bytes, pdf/docx/txt).",
            permission="readonly",
            handler=tool_extract_text,
        ),
    ]:
        try:
            registry.register(tool)
        except ValueError:
            pass

