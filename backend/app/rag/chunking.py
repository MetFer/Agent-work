from __future__ import annotations


def chunk_text(text: str, *, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    cleaned = "\n".join([line.rstrip() for line in text.splitlines()]).strip()
    if not cleaned:
        return []

    chunks: list[str] = []
    i = 0
    while i < len(cleaned):
        end = min(len(cleaned), i + max_chars)
        chunk = cleaned[i:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        i = max(0, end - overlap)
    return chunks
