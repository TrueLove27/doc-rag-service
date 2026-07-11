"""RAG query with Ollama/Groq generation and Chroma retrieval."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from app.clients.groq_client import GroqClient
from app.clients.ollama_client import OllamaClient
from app.core.config import get_settings
from app.models.schemas import ChunkResult, QueryRequest, QueryResponse
from app.rag.chroma_store import get_chroma_store
from app.rag.embedder import Embedder


class RagQueryService:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._store = get_chroma_store()
        self._embedder = Embedder()
        self._ollama = OllamaClient()
        self._groq = GroqClient()
        self._total_queries = 0
        self._last_query_at: datetime | None = None

    async def query_corpus(self, request: QueryRequest) -> QueryResponse:
        return await self._query_collection(
            request,
            collection="corpus",
            system_prompt=(
                "You are a voice analytics assistant. Answer using only the retrieved call "
                "transcript excerpts. Cite call patterns and industries when relevant."
            ),
        )

    async def query_playbook(self, request: QueryRequest) -> QueryResponse:
        return await self._query_collection(
            request,
            collection="playbook",
            system_prompt=(
                "You are an agent coaching assistant. Answer using only the retrieved playbook "
                "sections. Provide actionable guidance and cite which SOP section applies."
            ),
        )

    async def search_transcripts(self, request: QueryRequest) -> QueryResponse:
        """Semantic search only — no LLM generation."""
        start = time.perf_counter()
        top_k = request.top_k or self._settings.top_k
        embedding = await self._embedder.embed(request.question)
        raw = self._store.query_corpus(embedding, top_k)
        sources = self._parse_results(raw)

        self._total_queries += 1
        self._last_query_at = datetime.now(timezone.utc)

        return QueryResponse(
            question=request.question,
            answer="",
            sources=sources,
            retrieval_time_ms=round((time.perf_counter() - start) * 1000, 2),
            total_time_ms=round((time.perf_counter() - start) * 1000, 2),
            generator="search-only",
        )

    async def context_for_analysis(self, transcript: str, industry: str | None = None) -> dict:
        """Bundle playbook + similar call context for conversation-insights analyze."""
        query_text = transcript[:1500]
        top_k = 3

        embedding = await self._embedder.embed(query_text)
        corpus_raw = self._store.query_corpus(embedding, top_k)
        playbook_raw = self._store.query_playbooks(embedding, top_k)

        corpus_sources = self._parse_results(corpus_raw)
        playbook_sources = self._parse_results(playbook_raw, id_field="playbook_id", name_field="title")

        return {
            "similar_calls": [s.model_dump() for s in corpus_sources],
            "playbook_excerpts": [s.model_dump() for s in playbook_sources],
            "industry": industry,
        }

    async def _query_collection(
        self,
        request: QueryRequest,
        collection: str,
        system_prompt: str,
    ) -> QueryResponse:
        start = time.perf_counter()
        top_k = request.top_k or self._settings.top_k

        retrieval_start = time.perf_counter()
        embedding = await self._embedder.embed(request.question)

        if collection == "corpus":
            raw = self._store.query_corpus(embedding, top_k)
            id_field, name_field = "call_id", "summary"
        else:
            raw = self._store.query_playbooks(embedding, top_k)
            id_field, name_field = "playbook_id", "title"

        sources = self._parse_results(raw, id_field=id_field, name_field=name_field)
        retrieval_ms = (time.perf_counter() - retrieval_start) * 1000

        context = "\n\n".join(
            f"[{s.document_name}] (score {s.score:.3f})\n{s.text}" for s in sources
        )
        user_prompt = f"Question: {request.question}\n\nContext:\n{context}\n\nAnswer with citations:"

        gen_start = time.perf_counter()
        answer, generator = await self._generate(user_prompt, system_prompt)
        total_ms = (time.perf_counter() - start) * 1000

        self._total_queries += 1
        self._last_query_at = datetime.now(timezone.utc)

        return QueryResponse(
            question=request.question,
            answer=answer,
            sources=sources,
            retrieval_time_ms=round(retrieval_ms, 2),
            total_time_ms=round(total_ms, 2),
            generator=generator,
        )

    async def _generate(self, prompt: str, system: str) -> tuple[str, str]:
        try:
            if await self._ollama.is_available():
                return await self._ollama.generate(prompt, system), "ollama"
        except Exception:
            pass
        if self._groq.is_configured:
            return await self._groq.generate(prompt, system), "groq"
        return self._extractive_fallback(prompt), "extractive"

    @staticmethod
    def _extractive_fallback(prompt: str) -> str:
        if "Context:" in prompt:
            ctx = prompt.split("Context:", 1)[1].strip()
            return f"Based on retrieved context: {ctx[:600]}..."
        return "No LLM available. See retrieved source chunks."

    @staticmethod
    def _parse_results(
        raw: dict,
        id_field: str = "call_id",
        name_field: str = "summary",
    ) -> list[ChunkResult]:
        if not raw.get("ids") or not raw["ids"][0]:
            return []

        sources: list[ChunkResult] = []
        for i, chunk_id in enumerate(raw["ids"][0]):
            meta = raw["metadatas"][0][i] if raw.get("metadatas") else {}
            text = raw["documents"][0][i] if raw.get("documents") else ""
            distance = raw["distances"][0][i] if raw.get("distances") else 1.0
            score = max(0.0, 1.0 - distance)

            sources.append(
                ChunkResult(
                    chunk_id=chunk_id,
                    document_id=meta.get(id_field, chunk_id),
                    document_name=meta.get(name_field, meta.get("title", "unknown")),
                    text=text,
                    score=round(score, 4),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    metadata=meta,
                )
            )
        return sources

    async def get_status(self) -> dict:
        store_status = self._store.status()
        ollama_up = await self._ollama.is_available()
        return {
            **store_status,
            "ollama_available": ollama_up,
            "groq_configured": self._groq.is_configured,
            "embed_model": self._settings.embed_model,
            "llm_model": self._settings.llm_model,
            "total_queries": self._total_queries,
            "last_query_at": self._last_query_at,
        }
