from __future__ import annotations

from dataclasses import dataclass

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.settings import settings


Message = dict  # {"role": "system"|"user"|"assistant", "content": str}


@dataclass(frozen=True)
class ChatModel:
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
    def complete(self, *, messages: list[Message], temperature: float = 0.2) -> str:
        if self.is_mock():
            # Very small deterministic "model" for MVP flow wiring.
            user = "\n".join([m["content"] for m in messages if m.get("role") == "user"])
            return f"(mock)\n\n已收到需求：\n{user}\n\n提示：请配置 LLM_BASE_URL/LLM_API_KEY/LLM_MODEL 使用真实大模型。"

        url = self.base_url.rstrip("/") + "/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        with httpx.Client(timeout=60) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        return str(data["choices"][0]["message"]["content"])


def get_chat_model() -> ChatModel:
    return ChatModel(
        provider=settings.llm_provider,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
    )

