from datetime import datetime

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models.schemas import DocumentCreate, DocumentListResponse, DocumentResponse
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/documents", tags=["documents"])
ingestion_service = IngestionService()


def _to_response(record: dict) -> DocumentResponse:
    return DocumentResponse(
        id=record["id"],
        filename=record["filename"],
        size_bytes=record["size_bytes"],
        content_type=record["content_type"],
        tags=record.get("tags", []),
        chunk_count=record.get("chunk_count", 0),
        created_at=datetime.fromisoformat(record["created_at"]),
        updated_at=datetime.fromisoformat(record["updated_at"]),
    )


@router.get("", response_model=DocumentListResponse)
def list_documents() -> DocumentListResponse:
    docs = [_to_response(record) for record in ingestion_service.list_documents()]
    return DocumentListResponse(total=len(docs), documents=docs)


@router.post("", response_model=DocumentResponse, status_code=201)
def create_document(payload: DocumentCreate) -> DocumentResponse:
    try:
        record = ingestion_service.ingest_text(payload.filename, payload.content, tags=payload.tags)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _to_response(record)


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    tags: str = Form(default=""),
) -> DocumentResponse:
    tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
    try:
        record = await ingestion_service.ingest_upload(file, tags=tag_list or None)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _to_response(record)


@router.post("/import-samples", response_model=DocumentListResponse)
def import_sample_documents() -> DocumentListResponse:
    imported = ingestion_service.import_samples(auto_index=True)
    docs = [_to_response(record) for record in imported]
    return DocumentListResponse(total=len(docs), documents=docs)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str) -> None:
    deleted = ingestion_service.delete_document(document_id, auto_index=True)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
