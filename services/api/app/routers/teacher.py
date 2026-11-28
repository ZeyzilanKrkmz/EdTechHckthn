from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_backend
from app.models import TeacherDashboardResponse
from app.orchestration.services import KikoBackend
from app.routers.common import ERRORS, STUDENT_ID_PATTERN

router = APIRouter(prefix="/teacher", tags=["teacher"])


@router.get("/dashboard", response_model=TeacherDashboardResponse, responses=ERRORS)
def dashboard(
    student_id: Annotated[str | None, Query(pattern=STUDENT_ID_PATTERN)] = None,
    backend: KikoBackend = Depends(get_backend),
) -> TeacherDashboardResponse:
    return backend.dashboard(student_id)
