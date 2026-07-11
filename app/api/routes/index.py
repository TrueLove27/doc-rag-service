from fastapi import APIRouter

from app.models.schemas import IndexBuildResponse, IndexStatusResponse, StatsResponse
from app.services.indexing_service import IndexingService
from app.services.query_service import QueryService

router = APIRouter(tags=["index"])
indexing_service = IndexingService()
query_service = QueryService(indexing_service=indexing_service)


@router.get("/index/status", response_model=IndexStatusResponse)
def index_status() -> IndexStatusResponse:
    status = indexing_service.get_status()
    return IndexStatusResponse(**status)


@router.post("/index/build", response_model=IndexBuildResponse)
def build_index() -> IndexBuildResponse:
    result = indexing_service.build_index()
    return IndexBuildResponse(**result)


@router.delete("/index", status_code=204)
def clear_index() -> None:
    indexing_service.clear_index()


@router.get("/stats", response_model=StatsResponse)
def dashboard_stats() -> StatsResponse:
    return StatsResponse(**query_service.get_stats())
