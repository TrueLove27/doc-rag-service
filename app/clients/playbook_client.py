"""HTTP client for agent-playbook-service."""

from __future__ import annotations

import httpx

from app.core.config import Settings, get_settings


class PlaybookClient:
    def __init__(self, settings: Settings | None = None):
        self._settings = settings or get_settings()
        self._base = self._settings.playbook_service_url.rstrip("/")

    async def health(self) -> dict:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(f"{self._base}/api/v1/health")
            r.raise_for_status()
            return r.json()

    async def export_bulk(self) -> dict:
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.get(f"{self._base}/api/v1/export/bulk")
            r.raise_for_status()
            return r.json()
