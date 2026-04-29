from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.settings import settings


def _hash_to_unit_vector(text: str, dim: int) -> list[float]:
    # Deterministic mock embedding for dev/test when no provider configured.
    h = hashlib.sha256(text.encode("utf-8", errors="ignore")).digest()
    vals = []
    for i in range(dim):
        b = h[i % len(h)]
        vals.append((b / 255.0) * 2 - 1)
    norm = math.sqrt(sum(v * v for v in vals)) or 1.0
    return [v / norm for v in vals]


@dataclass(frozen=True)
class Embedder:
    provider: str
    base_url: str | None
    api_key: str | None
    model: str | None

    def is_mock(self) -> bool:
        if self.provider == "mock":
            return True
        if not self.base_url or not self.api_key or not self.model:
            return True
        return False

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, min=0.5, max=4))
    def embed_one(self, text: str) -> list[float]:
        dim = settings.embed_dim
        if self.is_mock():
            return _hash_to_unit_vector(text, dim)

        # OpenAI-compatible: POST {base_url}/v1/embeddings
        url = self.base_url.rstrip("/") + "/v1/embeddings"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {"model": self.model, "input": text}
        with httpx.Client(timeout=30) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        raw = list(map(float, data["data"][0]["embedding"]))
        if len(raw) == dim:
            return raw
        if len(raw) > dim:
            return raw[:dim]
        # pad (rare, but keeps DB inserts working)
        return raw + [0.0] * (dim - len(raw))


def get_embedder() -> Embedder:
    return Embedder(
        provider=settings.embed_provider,
        base_url=settings.embed_base_url,
        api_key=settings.embed_api_key,
        model=settings.embed_model,
    )
