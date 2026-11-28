from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_backend
from app.models import DemoResetResponse
from app.orchestration.services import KikoBackend
from app.routers.common import ERRORS, STUDENT_ID_PATTERN

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/reset", response_model=DemoResetResponse, responses=ERRORS)
def reset(
    student_id: Annotated[str, Query(pattern=STUDENT_ID_PATTERN)] = "stu_ece_8a",
    backend: KikoBackend = Depends(get_backend),
) -> DemoResetResponse:
    return backend.reset(student_id)
