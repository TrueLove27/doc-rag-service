import uuid

from app.core.config import Settings, get_settings


class ChunkingService:
    """Splits documents into overlapping text chunks."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def chunk_text(
        self,
        text: str,
        document_id: str,
        document_name: str,
    ) -> list[dict]:
        size = self.settings.chunk_size
        overlap = self.settings.chunk_overlap
        normalized = " ".join(text.split())

        if not normalized:
            return []

        chunks: list[dict] = []
        start = 0
        index = 0

        while start < len(normalized):
            end = start + size
            chunk_text = normalized[start:end].strip()
            if chunk_text:
                chunks.append(
                    {
                        "chunk_id": str(uuid.uuid4()),
                        "document_id": document_id,
                        "document_name": document_name,
                        "text": chunk_text,
                        "chunk_index": index,
                    }
                )
                index += 1
            if end >= len(normalized):
                break
            start = max(end - overlap, start + 1)

        return chunks
