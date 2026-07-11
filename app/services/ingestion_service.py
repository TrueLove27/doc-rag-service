from fastapi import UploadFile

from app.core.config import Settings, get_settings
from app.repositories.document_repository import DocumentRepository
from app.services.chunking_service import ChunkingService
from app.services.indexing_service import IndexingService


class IngestionService:
    """Handles document upload, validation, and optional auto-indexing."""

    def __init__(
        self,
        repository: DocumentRepository | None = None,
        chunking_service: ChunkingService | None = None,
        indexing_service: IndexingService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.repository = repository or DocumentRepository(self.settings)
        self.chunking_service = chunking_service or ChunkingService(self.settings)
        self.indexing_service = indexing_service or IndexingService(
            repository=self.repository,
            chunking_service=self.chunking_service,
            settings=self.settings,
        )

    def ingest_text(self, filename: str, content: str, tags: list[str] | None = None, auto_index: bool = True) -> dict:
        if not filename.strip():
            raise ValueError("Filename is required")
        if not content.strip():
            raise ValueError("Document content cannot be empty")

        ext = filename[filename.rfind(".") :] if "." in filename else ".txt"
        if ext.lower() not in self.settings.allowed_extensions:
            allowed = ", ".join(sorted(self.settings.allowed_extensions))
            raise ValueError(f"Unsupported file type '{ext}'. Allowed: {allowed}")

        record = self.repository.create(filename, content, tags=tags)
        if auto_index:
            self.indexing_service.build_index()
        return record

    async def ingest_upload(self, file: UploadFile, tags: list[str] | None = None, auto_index: bool = True) -> dict:
        raw = await file.read()
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Uploaded file must be UTF-8 encoded text") from exc

        filename = file.filename or "upload.txt"
        return self.ingest_text(filename, content, tags=tags, auto_index=auto_index)

    def import_samples(self, auto_index: bool = True) -> list[dict]:
        imported = self.repository.import_sample_docs()
        if imported and auto_index:
            self.indexing_service.build_index()
        return imported

    def delete_document(self, document_id: str, auto_index: bool = True) -> bool:
        deleted = self.repository.delete(document_id)
        if deleted and auto_index:
            self.indexing_service.build_index()
        return deleted

    def list_documents(self) -> list[dict]:
        return self.repository.list_all()
