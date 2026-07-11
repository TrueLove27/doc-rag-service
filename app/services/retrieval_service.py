from app.models.schemas import ChunkResult
from app.services.indexing_service import IndexingService


class RetrievalService:
    """Retrieves relevant document chunks for a query."""

    def __init__(self, indexing_service: IndexingService | None = None) -> None:
        self.indexing_service = indexing_service or IndexingService()

    def retrieve(self, question: str, top_k: int | None = None) -> list[ChunkResult]:
        k = top_k or self.indexing_service.settings.top_k
        hits = self.indexing_service.retriever.search(question, top_k=k)

        return [
            ChunkResult(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                document_name=chunk.document_name,
                text=chunk.text,
                score=round(score, 4),
                chunk_index=chunk.chunk_index,
            )
            for chunk, score in hits
        ]
