from fastapi import APIRouter, HTTPException

from app.models.schemas import SyncResponse
from app.services.sync_service import SyncService

router = APIRouter(prefix="/sync", tags=["sync"])
_sync = SyncService()


@router.post("/corpus", response_model=SyncResponse)
async def sync_corpus() -> SyncResponse:
    try:
        result = await _sync.sync_corpus()
        return SyncResponse(success=True, message="Corpus synced", details=result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/playbooks", response_model=SyncResponse)
async def sync_playbooks() -> SyncResponse:
    try:
        result = await _sync.sync_playbooks()
        return SyncResponse(success=True, message="Playbooks synced", details=result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/all", response_model=SyncResponse)
async def sync_all() -> SyncResponse:
    try:
        result = await _sync.sync_all()
        return SyncResponse(success=True, message="Full platform sync complete", details=result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
