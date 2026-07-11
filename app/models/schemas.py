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
    metadata: dict[str, Any] = Field(default_factory=dict)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    top_k: int | None = Field(default=None, ge=1, le=20)
    retrieval_only: bool = False
    industry: str | None = None
    category: str | None = None


class TranscriptRequest(BaseModel):
    transcript: str = Field(..., min_length=10, max_length=20000)
    industry: str | None = None


class AgentBriefRequest(BaseModel):
    agent_id: str = Field(..., min_length=1)
    industry: str | None = None
    specialties: list[str] = Field(default_factory=list)


class ComplianceScanResponse(BaseModel):
    risk_level: str
    flags: list[str]
    matched_keywords: list[str]
    playbook_refs: list[ChunkResult]
    escalation_required: bool
    recommendation: str


class ScriptSuggestResponse(BaseModel):
    suggested_script: str
    sources: list[ChunkResult]
    generator: str


class PreCallBriefResponse(BaseModel):
    agent_id: str
    industry: str | None
    summary: str
    playbooks: list[ChunkResult]
    tips: list[str]


class TopicInsight(BaseModel):
    topic: str
    count: int
    sample_text: str


class TopicsResponse(BaseModel):
    industry: str | None
    topics: list[TopicInsight]


class AgentDigestResponse(BaseModel):
    agent_id: str
    summary: str
    focus_areas: list[str]
    recommended_playbooks: list[ChunkResult]


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[ChunkResult]
    retrieval_time_ms: float
    total_time_ms: float
    generator: str = "unknown"


class ContextRequest(BaseModel):
    transcript: str = Field(..., min_length=10, max_length=20000)
    industry: str | None = None


class ContextResponse(BaseModel):
    similar_calls: list[ChunkResult]
    playbook_excerpts: list[ChunkResult]
    industry: str | None = None


class SyncResponse(BaseModel):
    success: bool
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class RagStatusResponse(BaseModel):
    corpus_chunks: int
    playbook_chunks: int
    last_sync_at: datetime | None
    ollama_available: bool
    groq_configured: bool
    embed_model: str
    llm_model: str
    total_queries: int
    last_query_at: datetime | None
    corpus_service_url: str
    playbook_service_url: str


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
