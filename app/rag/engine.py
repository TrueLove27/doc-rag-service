"""TF-IDF retrieval engine for document chunks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _tokenize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


@dataclass
class IndexedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    text: str
    chunk_index: int


@dataclass
class TfidfRetriever:
    """Builds and queries a TF-IDF index over document chunks."""

    index_path: Path
    min_score: float = 0.01
    _lock: Lock = field(default_factory=Lock, repr=False)
    _vectorizer: TfidfVectorizer | None = field(default=None, repr=False)
    _matrix: np.ndarray | None = field(default=None, repr=False)
    _chunks: list[IndexedChunk] = field(default_factory=list, repr=False)
    _last_built_at: datetime | None = field(default=None, repr=False)

    def build(self, chunks: list[IndexedChunk]) -> None:
        with self._lock:
            self._chunks = chunks
            if not chunks:
                self._vectorizer = None
                self._matrix = None
                self._last_built_at = datetime.now(timezone.utc)
                self._persist()
                return

            corpus = [_tokenize(chunk.text) for chunk in chunks]
            self._vectorizer = TfidfVectorizer(
                stop_words="english",
                max_features=10000,
                ngram_range=(1, 2),
            )
            self._matrix = self._vectorizer.fit_transform(corpus)
            self._last_built_at = datetime.now(timezone.utc)
            self._persist()

    def search(self, query: str, top_k: int = 5) -> list[tuple[IndexedChunk, float]]:
        with self._lock:
            if not self._chunks or self._vectorizer is None or self._matrix is None:
                return []

            query_vec = self._vectorizer.transform([_tokenize(query)])
            scores = cosine_similarity(query_vec, self._matrix).flatten()
            ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)

            results: list[tuple[IndexedChunk, float]] = []
            for idx, score in ranked[:top_k]:
                if score < self.min_score:
                    continue
                results.append((self._chunks[idx], float(score)))
            return results

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    @property
    def vocabulary_size(self) -> int:
        if self._vectorizer is None:
            return 0
        return len(self._vectorizer.vocabulary_)

    @property
    def is_built(self) -> bool:
        return self._matrix is not None and len(self._chunks) > 0

    @property
    def last_built_at(self) -> datetime | None:
        return self._last_built_at

    def _persist(self) -> None:
        payload = {
            "last_built_at": self._last_built_at.isoformat() if self._last_built_at else None,
            "chunks": [
                {
                    "chunk_id": c.chunk_id,
                    "document_id": c.document_id,
                    "document_name": c.document_name,
                    "text": c.text,
                    "chunk_index": c.chunk_index,
                }
                for c in self._chunks
            ],
        }
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.index_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> bool:
        if not self.index_path.exists():
            return False

        payload = json.loads(self.index_path.read_text(encoding="utf-8"))
        chunks = [
            IndexedChunk(
                chunk_id=item["chunk_id"],
                document_id=item["document_id"],
                document_name=item["document_name"],
                text=item["text"],
                chunk_index=item["chunk_index"],
            )
            for item in payload.get("chunks", [])
        ]

        if not chunks:
            return False

        self.build(chunks)
        built_at = payload.get("last_built_at")
        if built_at:
            self._last_built_at = datetime.fromisoformat(built_at)
        return True

    def clear(self) -> None:
        with self._lock:
            self._vectorizer = None
            self._matrix = None
            self._chunks = []
            self._last_built_at = None
            if self.index_path.exists():
                self.index_path.unlink()
