from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.models.schemas import ContextRequest, ContextResponse, QueryRequest, QueryResponse, RagStatusResponse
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


@router.get("/status", response_model=RagStatusResponse)
async def rag_status() -> RagStatusResponse:
    settings = get_settings()
    status = await _rag.get_status()
    return RagStatusResponse(
        **status,
        corpus_service_url=settings.corpus_service_url,
        playbook_service_url=settings.playbook_service_url,
    )
