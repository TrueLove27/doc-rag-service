"""Embedding pipeline with Ollama primary."""

from __future__ import annotations

import hashlib

from app.clients.ollama_client import OllamaClient
from app.core.config import Settings, get_settings


class Embedder:
    def __init__(self, settings: Settings | None = None):
        self._settings = settings or get_settings()
        self._ollama = OllamaClient(self._settings)

    async def embed(self, text: str) -> list[float]:
        try:
            return await self._ollama.embed(text)
        except Exception:
            return self._fallback_embed(text)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        results: list[list[float]] = []
        for text in texts:
            results.append(await self.embed(text))
        return results

    def _fallback_embed(self, text: str) -> list[float]:
        """Deterministic hash-based fallback when Ollama is unavailable."""
        dims = self._settings.embed_fallback_dims
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vec = []
        for i in range(dims):
            byte = digest[i % len(digest)]
            vec.append((byte / 255.0) * 2 - 1)
        return vec
