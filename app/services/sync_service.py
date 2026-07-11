"""Sync call corpus and playbooks into Chroma."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from app.clients.corpus_client import CorpusClient
from app.clients.playbook_client import PlaybookClient
from app.core.config import get_settings
from app.rag.chunker import chunk_text
from app.rag.chroma_store import get_chroma_store
from app.rag.embedder import Embedder


class SyncService:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._corpus = CorpusClient()
        self._playbook = PlaybookClient()
        self._store = get_chroma_store()
        self._embedder = Embedder()

    async def sync_corpus(self) -> dict:
        start = time.perf_counter()
        bundle = await self._corpus.export_bulk()
        calls = bundle.get("calls", [])

        self._store.reset_collection(self._settings.collection_corpus)

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict] = []

        for call in calls:
            transcript = call.get("transcript", "")
            chunks = chunk_text(transcript)
            for idx, chunk in enumerate(chunks):
                cid = f"{call['id']}_chunk_{idx}"
                ids.append(cid)
                documents.append(chunk)
                metadatas.append(
                    {
                        "call_id": call["id"],
                        "industry": call.get("industry", ""),
                        "intent": call.get("intent", "") or "",
                        "outcome": call.get("outcome", ""),
                        "sentiment": call.get("sentiment", ""),
                        "summary": call.get("summary", "")[:200],
                        "chunk_index": idx,
                        "source": call.get("source", ""),
                    }
                )

        embeddings = await self._embedder.embed_batch(documents)
        count = self._store.upsert_corpus_chunks(ids, documents, embeddings, metadatas)
        elapsed = round((time.perf_counter() - start) * 1000, 2)

        return {
            "success": True,
            "collection": self._settings.collection_corpus,
            "calls_processed": len(calls),
            "chunks_indexed": count,
            "elapsed_ms": elapsed,
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }

    async def sync_playbooks(self) -> dict:
        start = time.perf_counter()
        bundle = await self._playbook.export_bulk()
        playbooks = bundle.get("playbooks", [])

        self._store.reset_collection(self._settings.collection_playbooks)

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict] = []

        for pb in playbooks:
            for idx, section in enumerate(pb.get("sections", [])):
                text = f"{section.get('heading', '')}\n{section.get('body', '')}".strip()
                chunks = chunk_text(text)
                for cidx, chunk in enumerate(chunks):
                    sid = f"{pb['id']}_s{idx}_c{cidx}"
                    ids.append(sid)
                    documents.append(chunk)
                    metadatas.append(
                        {
                            "playbook_id": pb["id"],
                            "title": pb.get("title", ""),
                            "industry": pb.get("industry", ""),
                            "section": section.get("heading", ""),
                            "tags": ",".join(pb.get("tags", [])),
                            "chunk_index": cidx,
                            "source": pb.get("source", ""),
                        }
                    )

        embeddings = await self._embedder.embed_batch(documents)
        count = self._store.upsert_playbook_chunks(ids, documents, embeddings, metadatas)
        elapsed = round((time.perf_counter() - start) * 1000, 2)

        return {
            "success": True,
            "collection": self._settings.collection_playbooks,
            "playbooks_processed": len(playbooks),
            "chunks_indexed": count,
            "elapsed_ms": elapsed,
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }

    async def sync_all(self) -> dict:
        corpus_result = await self.sync_corpus()
        playbook_result = await self.sync_playbooks()
        return {
            "success": True,
            "corpus": corpus_result,
            "playbooks": playbook_result,
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }
