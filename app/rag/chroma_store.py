"""Chroma vector store wrapper."""

from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import Any

import chromadb

from app.core.config import Settings, get_settings


class ChromaStore:
    def __init__(self, settings: Settings | None = None):
        self._settings = settings or get_settings()
        self._lock = threading.RLock()
        self._client = chromadb.PersistentClient(path=str(self._settings.chroma_dir))
        self._corpus = self._client.get_or_create_collection(self._settings.collection_corpus)
        self._playbooks = self._client.get_or_create_collection(self._settings.collection_playbooks)
        self._last_sync_at: datetime | None = None

    def reset_collection(self, name: str) -> None:
        with self._lock:
            try:
                self._client.delete_collection(name)
            except Exception:
                pass
            if name == self._settings.collection_corpus:
                self._corpus = self._client.get_or_create_collection(name)
            else:
                self._playbooks = self._client.get_or_create_collection(name)

    def upsert_corpus_chunks(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> int:
        with self._lock:
            batch_size = 100
            total = 0
            for i in range(0, len(ids), batch_size):
                self._corpus.upsert(
                    ids=ids[i : i + batch_size],
                    documents=documents[i : i + batch_size],
                    embeddings=embeddings[i : i + batch_size],
                    metadatas=metadatas[i : i + batch_size],
                )
                total += len(ids[i : i + batch_size])
            self._last_sync_at = datetime.now(timezone.utc)
            return total

    def upsert_playbook_chunks(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> int:
        with self._lock:
            batch_size = 100
            total = 0
            for i in range(0, len(ids), batch_size):
                self._playbooks.upsert(
                    ids=ids[i : i + batch_size],
                    documents=documents[i : i + batch_size],
                    embeddings=embeddings[i : i + batch_size],
                    metadatas=metadatas[i : i + batch_size],
                )
                total += len(ids[i : i + batch_size])
            self._last_sync_at = datetime.now(timezone.utc)
            return total

    def query_corpus(self, embedding: list[float], top_k: int) -> dict:
        with self._lock:
            return self._corpus.query(
                query_embeddings=[embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )

    def query_playbooks(self, embedding: list[float], top_k: int) -> dict:
        with self._lock:
            return self._playbooks.query(
                query_embeddings=[embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"],
            )

    def status(self) -> dict:
        return {
            "corpus_chunks": self._corpus.count(),
            "playbook_chunks": self._playbooks.count(),
            "last_sync_at": self._last_sync_at,
        }


_store: ChromaStore | None = None


def get_chroma_store() -> ChromaStore:
    global _store
    if _store is None:
        _store = ChromaStore()
    return _store
