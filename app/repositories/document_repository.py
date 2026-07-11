import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from app.core.config import Settings, get_settings


class DocumentRepository:
    """Persists document metadata as JSON and raw files on disk."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._lock = Lock()
        self._ensure_metadata()

    def _ensure_metadata(self) -> None:
        if not self.settings.metadata_file.exists():
            self._write_metadata({"documents": []})

    def _read_metadata(self) -> dict:
        with self._lock:
            if not self.settings.metadata_file.exists():
                return {"documents": []}
            return json.loads(self.settings.metadata_file.read_text(encoding="utf-8"))

    def _write_metadata(self, data: dict) -> None:
        with self._lock:
            self.settings.metadata_file.write_text(
                json.dumps(data, indent=2, default=str),
                encoding="utf-8",
            )

    def list_all(self) -> list[dict]:
        return self._read_metadata().get("documents", [])

    def get_by_id(self, document_id: str) -> dict | None:
        for doc in self.list_all():
            if doc["id"] == document_id:
                return doc
        return None

    def create(self, filename: str, content: str, tags: list[str] | None = None) -> dict:
        document_id = str(uuid.uuid4())
        safe_name = Path(filename).name
        stored_path = self.settings.documents_dir / f"{document_id}_{safe_name}"
        encoded = content.encode("utf-8")

        stored_path.write_bytes(encoded)
        now = datetime.now(timezone.utc).isoformat()

        record = {
            "id": document_id,
            "filename": safe_name,
            "stored_path": str(stored_path),
            "size_bytes": len(encoded),
            "content_type": "text/plain",
            "tags": tags or [],
            "chunk_count": 0,
            "created_at": now,
            "updated_at": now,
        }

        data = self._read_metadata()
        data["documents"].append(record)
        self._write_metadata(data)
        return record

    def update_chunk_count(self, document_id: str, chunk_count: int) -> None:
        data = self._read_metadata()
        for doc in data["documents"]:
            if doc["id"] == document_id:
                doc["chunk_count"] = chunk_count
                doc["updated_at"] = datetime.now(timezone.utc).isoformat()
                break
        self._write_metadata(data)

    def read_content(self, document_id: str) -> str | None:
        doc = self.get_by_id(document_id)
        if not doc:
            return None
        path = Path(doc["stored_path"])
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    def delete(self, document_id: str) -> bool:
        data = self._read_metadata()
        remaining = []
        deleted = False

        for doc in data["documents"]:
            if doc["id"] == document_id:
                path = Path(doc["stored_path"])
                if path.exists():
                    path.unlink()
                deleted = True
            else:
                remaining.append(doc)

        if deleted:
            data["documents"] = remaining
            self._write_metadata(data)
        return deleted

    def total_size_bytes(self) -> int:
        return sum(doc.get("size_bytes", 0) for doc in self.list_all())

    def import_sample_docs(self) -> list[dict]:
        imported: list[dict] = []
        sample_dir = self.settings.sample_docs_dir
        if not sample_dir.exists():
            return imported

        existing_names = {doc["filename"] for doc in self.list_all()}
        for path in sorted(sample_dir.glob("*.txt")):
            if path.name in existing_names:
                continue
            content = path.read_text(encoding="utf-8")
            tag = path.stem.replace("_", " ")
            imported.append(self.create(path.name, content, tags=[tag, "sample"]))
        return imported

    def clear_all(self) -> None:
        if self.settings.documents_dir.exists():
            shutil.rmtree(self.settings.documents_dir)
        self.settings.documents_dir.mkdir(parents=True, exist_ok=True)
        self._write_metadata({"documents": []})
