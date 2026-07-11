"""Ollama embedding and generation client."""

from __future__ import annotations

import httpx

from app.core.config import Settings, get_settings


class OllamaClient:
    def __init__(self, settings: Settings | None = None):
        self._settings = settings or get_settings()
        self._base = self._settings.ollama_base_url.rstrip("/")

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                r = await client.get(f"{self._base}/api/tags")
                return r.status_code == 200
        except httpx.HTTPError:
            return False

    async def embed(self, text: str) -> list[float]:
        payload = {"model": self._settings.embed_model, "prompt": text}
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(f"{self._base}/api/embeddings", json=payload)
            r.raise_for_status()
            data = r.json()
            return data["embedding"]

    async def generate(self, prompt: str, system: str | None = None) -> str:
        full_prompt = f"{system}\n\n{prompt}" if system else prompt
        payload = {
            "model": self._settings.llm_model,
            "prompt": full_prompt,
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(f"{self._base}/api/generate", json=payload)
            r.raise_for_status()
            return r.json()["response"].strip()
