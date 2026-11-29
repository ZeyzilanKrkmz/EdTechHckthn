"""GET /api/scenarios (contract 2.2): the tasks the student UI can offer."""

from fastapi import APIRouter, Depends

from app.dependencies import get_backend
from app.models import ScenarioSummary
from app.orchestration.services import KikoBackend

router = APIRouter(tags=["scenarios"])


@router.get("/scenarios", response_model=list[ScenarioSummary])
def scenarios(backend: KikoBackend = Depends(get_backend)) -> list[ScenarioSummary]:
    return backend.scenarios()
