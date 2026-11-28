from fastapi import APIRouter, Depends

from app.dependencies import get_backend
from app.models import (
    ErrorResponse,
    SimulationChatRequest,
    SimulationChatResponse,
    SimulationEvaluateRequest,
    SimulationEvaluateResponse,
)
from app.orchestration.services import KikoBackend
from app.routers.common import ERRORS

router = APIRouter(prefix="/simulation", tags=["simulation"])

_AI_ERRORS = ERRORS | {
    409: {"model": ErrorResponse, "description": "Çakışma"},
    502: {"model": ErrorResponse, "description": "AI çıktısı geçersiz"},
    503: {"model": ErrorResponse, "description": "AI/DB erişilemiyor"},
    504: {"model": ErrorResponse, "description": "AI zaman aşımı"},
}


@router.post("/chat", response_model=SimulationChatResponse, responses=_AI_ERRORS)
def chat(
    body: SimulationChatRequest, backend: KikoBackend = Depends(get_backend)
) -> SimulationChatResponse:
    return backend.chat(body)


@router.post("/evaluate", response_model=SimulationEvaluateResponse, responses=_AI_ERRORS)
def evaluate(
    body: SimulationEvaluateRequest, backend: KikoBackend = Depends(get_backend)
) -> SimulationEvaluateResponse:
    return backend.evaluate(body)
