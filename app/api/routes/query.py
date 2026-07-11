from fastapi import APIRouter, HTTPException

from app.models.schemas import QueryRequest, QueryResponse
from app.services.query_service import QueryService

router = APIRouter(prefix="/query", tags=["query"])
query_service = QueryService()


@router.post("", response_model=QueryResponse)
def ask_question(payload: QueryRequest) -> QueryResponse:
    try:
        return query_service.ask(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
