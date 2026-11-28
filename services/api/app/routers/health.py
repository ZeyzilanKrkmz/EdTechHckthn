from fastapi import APIRouter, Depends

from app.dependencies import get_backend
from app.models import HealthResponse
from app.orchestration.services import KikoBackend

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(backend: KikoBackend = Depends(get_backend)) -> HealthResponse:
    return backend.health()
