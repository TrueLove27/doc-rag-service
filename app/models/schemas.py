from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime


class DocumentCreate(BaseModel):
    filename: str
    content: str
    tags: list[str] = Field(default_factory=list)


class DocumentResponse(BaseModel):
    id: str
    filename: str
    size_bytes: int
    content_type: str
    tags: list[str]
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentResponse]


class ChunkResult(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    text: str
    score: float
    chunk_index: int


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[ChunkResult]
    retrieval_time_ms: float
    total_time_ms: float


class IndexStatusResponse(BaseModel):
    is_built: bool
    document_count: int
    chunk_count: int
    vocabulary_size: int
    last_built_at: datetime | None
    index_size_bytes: int


class IndexBuildResponse(BaseModel):
    success: bool
    message: str
    document_count: int
    chunk_count: int
    build_time_ms: float


class StatsResponse(BaseModel):
    document_count: int
    total_size_bytes: int
    chunk_count: int
    index_built: bool
    last_query_at: datetime | None
    total_queries: int
    top_tags: list[dict[str, Any]]
