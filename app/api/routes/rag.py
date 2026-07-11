from fastapi import APIRouter, HTTPException, Query

from app.core.config import get_settings
from app.models.schemas import (
    AgentBriefRequest,
    AgentDigestResponse,
    ComplianceScanResponse,
    ContextRequest,
    ContextResponse,
    PreCallBriefResponse,
    QueryRequest,
    QueryResponse,
    RagStatusResponse,
    ScriptSuggestResponse,
    TopicsResponse,
    TranscriptRequest,
)
from app.services.rag_query_service import RagQueryService

router = APIRouter(tags=["rag"])
_rag = RagQueryService()


@router.post("/query/playbook", response_model=QueryResponse)
async def query_playbook(request: QueryRequest) -> QueryResponse:
    try:
        return await _rag.query_playbook(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/query/corpus", response_model=QueryResponse)
async def query_corpus(request: QueryRequest) -> QueryResponse:
    try:
        return await _rag.query_corpus(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/search/transcripts", response_model=QueryResponse)
async def search_transcripts(request: QueryRequest) -> QueryResponse:
    try:
        return await _rag.search_transcripts(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/context/for-analysis", response_model=ContextResponse)
async def context_for_analysis(request: ContextRequest) -> ContextResponse:
    try:
        raw = await _rag.context_for_analysis(request.transcript, request.industry)
        from app.models.schemas import ChunkResult

        return ContextResponse(
            similar_calls=[ChunkResult(**s) for s in raw["similar_calls"]],
            playbook_excerpts=[ChunkResult(**s) for s in raw["playbook_excerpts"]],
            industry=raw.get("industry"),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/scan/compliance", response_model=ComplianceScanResponse)
async def scan_compliance(request: TranscriptRequest) -> ComplianceScanResponse:
    try:
        from app.models.schemas import ChunkResult

        raw = await _rag.scan_compliance(request.transcript)
        return ComplianceScanResponse(
            **raw,
            playbook_refs=[ChunkResult(**r) for r in raw["playbook_refs"]],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/suggest/script", response_model=ScriptSuggestResponse)
async def suggest_script(request: TranscriptRequest) -> ScriptSuggestResponse:
    try:
        from app.models.schemas import ChunkResult

        raw = await _rag.suggest_script(request.transcript, request.industry)
        return ScriptSuggestResponse(
            **raw,
            sources=[ChunkResult(**s) for s in raw["sources"]],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/brief/pre-call", response_model=PreCallBriefResponse)
async def pre_call_brief(request: AgentBriefRequest) -> PreCallBriefResponse:
    try:
        from app.models.schemas import ChunkResult

        raw = await _rag.pre_call_brief(request.agent_id, request.industry, request.specialties)
        return PreCallBriefResponse(
            **raw,
            playbooks=[ChunkResult(**p) for p in raw["playbooks"]],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/match/best-practices", response_model=QueryResponse)
async def match_best_practices(request: QueryRequest) -> QueryResponse:
    try:
        return await _rag.match_best_practices(request.question, request.industry)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/insights/topics", response_model=TopicsResponse)
async def topic_insights(industry: str | None = Query(default=None)) -> TopicsResponse:
    try:
        from app.models.schemas import TopicInsight

        raw = await _rag.get_topic_insights(industry)
        return TopicsResponse(
            industry=raw["industry"],
            topics=[TopicInsight(**t) for t in raw["topics"]],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/digest/agent", response_model=AgentDigestResponse)
async def agent_digest(request: AgentBriefRequest) -> AgentDigestResponse:
    try:
        from app.models.schemas import ChunkResult

        raw = await _rag.agent_digest(request.agent_id, request.industry)
        return AgentDigestResponse(
            **raw,
            recommended_playbooks=[ChunkResult(**p) for p in raw["recommended_playbooks"]],
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/status", response_model=RagStatusResponse)
async def rag_status() -> RagStatusResponse:
    settings = get_settings()
    status = await _rag.get_status()
    return RagStatusResponse(
        **status,
        corpus_service_url=settings.corpus_service_url,
        playbook_service_url=settings.playbook_service_url,
    )
