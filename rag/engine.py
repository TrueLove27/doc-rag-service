"""TF-IDF based retriever — no external APIs."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class Chunk:
    doc_id: str
    title: str
    text: str
    source: str


@dataclass
class RetrievalResult:
    chunk: Chunk
    score: float


def _chunk_text(text: str, doc_id: str, title: str, source: str, size: int = 400) -> list[Chunk]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[Chunk] = []
    buf = ""
    idx = 0
    for para in paragraphs:
        if len(buf) + len(para) > size and buf:
            chunks.append(Chunk(doc_id=f"{doc_id}-{idx}", title=title, text=buf.strip(), source=source))
            idx += 1
            buf = para
        else:
            buf = f"{buf}\n\n{para}".strip() if buf else para
    if buf:
        chunks.append(Chunk(doc_id=f"{doc_id}-{idx}", title=title, text=buf.strip(), source=source))
    return chunks


class TfidfRetriever:
    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectorizer = TfidfVectorizer(stop_words="english", max_features=8000)
        self._matrix = None

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    def index_documents(self, documents: list[tuple[str, str, str]]) -> int:
        """Index list of (doc_id, title, full_text) tuples."""
        self._chunks = []
        for doc_id, title, text in documents:
            self._chunks.extend(_chunk_text(text, doc_id, title, doc_id))
        if not self._chunks:
            self._matrix = None
            return 0
        corpus = [c.text for c in self._chunks]
        self._matrix = self._vectorizer.fit_transform(corpus)
        return len(self._chunks)

    def add_document(self, doc_id: str, title: str, text: str) -> int:
        new_chunks = _chunk_text(text, doc_id, title, doc_id)
        self._chunks.extend(new_chunks)
        corpus = [c.text for c in self._chunks]
        self._matrix = self._vectorizer.fit_transform(corpus)
        return len(new_chunks)

    def search(self, query: str, top_k: int = 3) -> list[RetrievalResult]:
        if not self._chunks or self._matrix is None:
            return []
        q_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(q_vec, self._matrix).flatten()
        top_idx = np.argsort(scores)[::-1][:top_k]
        return [
            RetrievalResult(chunk=self._chunks[i], score=round(float(scores[i]), 4))
            for i in top_idx
            if scores[i] > 0
        ]

    def generate_answer(self, query: str, results: list[RetrievalResult]) -> str:
        if not results:
            return "No relevant documents found. Try rephrasing your question or uploading more docs."
        context = "\n\n---\n\n".join(
            f"[{r.chunk.title}] (score={r.score})\n{r.chunk.text}" for r in results
        )
        return (
            f"Based on {len(results)} retrieved section(s):\n\n"
            f"{context}\n\n"
            f"---\nSummary for \"{query}\": "
            f"The most relevant passage is from \"{results[0].chunk.title}\" — "
            f"see excerpts above for details."
        )
