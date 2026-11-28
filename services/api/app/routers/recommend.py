from fastapi import APIRouter, Depends

from app.dependencies import get_backend
from app.models import RecommendRequest, RecommendResponse
from app.orchestration.services import KikoBackend
from app.routers.common import ERRORS

router = APIRouter(tags=["recommend"])


@router.post("/recommend", response_model=RecommendResponse, responses=ERRORS)
def recommend(
    body: RecommendRequest, backend: KikoBackend = Depends(get_backend)
) -> RecommendResponse:
    return backend.recommend(body)
