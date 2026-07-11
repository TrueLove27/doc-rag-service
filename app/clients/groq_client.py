"""Groq API fallback for generation."""

from __future__ import annotations

import httpx

from app.core.config import Settings, get_settings


class GroqClient:
    def __init__(self, settings: Settings | None = None):
        self._settings = settings or get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.groq_api_key)

    async def generate(self, prompt: str, system: str | None = None) -> str:
        if not self.is_configured:
            raise RuntimeError("Groq API key not configured")

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self._settings.groq_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self._settings.groq_model,
            "messages": messages,
            "max_tokens": 1024,
            "temperature": 0.2,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()
