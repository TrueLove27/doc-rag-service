import time

from app.core.config import Settings, get_settings
from app.rag.engine import IndexedChunk, TfidfRetriever
from app.repositories.document_repository import DocumentRepository
from app.services.chunking_service import ChunkingService


class IndexingService:
    """Orchestrates chunk generation and TF-IDF index construction."""

    def __init__(
        self,
        repository: DocumentRepository | None = None,
        chunking_service: ChunkingService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.repository = repository or DocumentRepository(self.settings)
        self.chunking_service = chunking_service or ChunkingService(self.settings)
        self.retriever = TfidfRetriever(
            index_path=self.settings.index_file,
            min_score=self.settings.min_score,
        )
        self.retriever.load()

    def build_index(self) -> dict:
        start = time.perf_counter()
        documents = self.repository.list_all()
        all_chunks: list[IndexedChunk] = []

        for doc in documents:
            content = self.repository.read_content(doc["id"])
            if not content:
                continue

            raw_chunks = self.chunking_service.chunk_text(content, doc["id"], doc["filename"])
            self.repository.update_chunk_count(doc["id"], len(raw_chunks))

            for chunk in raw_chunks:
                all_chunks.append(
                    IndexedChunk(
                        chunk_id=chunk["chunk_id"],
                        document_id=chunk["document_id"],
                        document_name=chunk["document_name"],
                        text=chunk["text"],
                        chunk_index=chunk["chunk_index"],
                    )
                )

        self.retriever.build(all_chunks)
        elapsed_ms = (time.perf_counter() - start) * 1000

        return {
            "success": True,
            "message": "Index built successfully",
            "document_count": len(documents),
            "chunk_count": len(all_chunks),
            "build_time_ms": round(elapsed_ms, 2),
        }

    def get_status(self) -> dict:
        documents = self.repository.list_all()
        index_size = self.settings.index_file.stat().st_size if self.settings.index_file.exists() else 0

        return {
            "is_built": self.retriever.is_built,
            "document_count": len(documents),
            "chunk_count": self.retriever.chunk_count,
            "vocabulary_size": self.retriever.vocabulary_size,
            "last_built_at": self.retriever.last_built_at,
            "index_size_bytes": index_size,
        }

    def clear_index(self) -> None:
        self.retriever.clear()
