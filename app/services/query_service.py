import re
import time
from collections import Counter
from datetime import datetime, timezone

from app.models.schemas import QueryRequest, QueryResponse
from app.services.indexing_service import IndexingService
from app.services.retrieval_service import RetrievalService


class QueryService:
    """Runs retrieval-augmented generation using TF-IDF context (no external LLM)."""

    def __init__(
        self,
        retrieval_service: RetrievalService | None = None,
        indexing_service: IndexingService | None = None,
    ) -> None:
        self.indexing_service = indexing_service or IndexingService()
        self.retrieval_service = retrieval_service or RetrievalService(self.indexing_service)
        self._total_queries = 0
        self._last_query_at: datetime | None = None

    def ask(self, request: QueryRequest) -> QueryResponse:
        total_start = time.perf_counter()
        retrieval_start = time.perf_counter()

        if not self.indexing_service.retriever.is_built:
            raise ValueError("Search index is not built. Upload documents and rebuild the index.")

        sources = self.retrieval_service.retrieve(request.question, request.top_k)
        retrieval_ms = (time.perf_counter() - retrieval_start) * 1000

        answer = self._synthesize_answer(request.question, sources)
        total_ms = (time.perf_counter() - total_start) * 1000

        self._total_queries += 1
        self._last_query_at = datetime.now(timezone.utc)

        return QueryResponse(
            question=request.question,
            answer=answer,
            sources=sources,
            retrieval_time_ms=round(retrieval_ms, 2),
            total_time_ms=round(total_ms, 2),
        )

    def _synthesize_answer(self, question: str, sources: list) -> str:
        if not sources:
            return (
                "I could not find relevant information in the indexed documents for your question. "
                "Try rephrasing or add more documents and rebuild the index."
            )

        question_terms = set(re.findall(r"[a-z0-9]+", question.lower()))
        scored_sentences: list[tuple[str, float, str]] = []

        for source in sources:
            sentences = re.split(r"(?<=[.!?])\s+", source.text)
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) < 20:
                    continue
                sentence_terms = set(re.findall(r"[a-z0-9]+", sentence.lower()))
                overlap = len(question_terms & sentence_terms)
                relevance = overlap + source.score
                scored_sentences.append((sentence, relevance, source.document_name))

        scored_sentences.sort(key=lambda item: item[1], reverse=True)
        top_sentences = scored_sentences[:3]

        if not top_sentences:
            top_sentences = [(sources[0].text[:400], sources[0].score, sources[0].document_name)]

        unique_docs = sorted({name for _, _, name in top_sentences})
        body = " ".join(sentence for sentence, _, _ in top_sentences)
        doc_list = ", ".join(unique_docs)

        return (
            f"Based on {len(sources)} retrieved chunk(s) from {doc_list}: {body} "
            f"(Answer synthesized from TF-IDF retrieval — no external LLM used.)"
        )

    def get_stats(self) -> dict:
        documents = self.indexing_service.repository.list_all()
        tag_counter: Counter[str] = Counter()
        for doc in documents:
            tag_counter.update(doc.get("tags", []))

        status = self.indexing_service.get_status()
        return {
            "document_count": status["document_count"],
            "total_size_bytes": self.indexing_service.repository.total_size_bytes(),
            "chunk_count": status["chunk_count"],
            "index_built": status["is_built"],
            "last_query_at": self._last_query_at,
            "total_queries": self._total_queries,
            "top_tags": [{"tag": tag, "count": count} for tag, count in tag_counter.most_common(10)],
        }
