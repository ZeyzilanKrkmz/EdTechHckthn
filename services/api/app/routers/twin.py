from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import get_backend
from app.models import StudentTwin
from app.orchestration.services import KikoBackend
from app.routers.common import ERRORS, STUDENT_ID_PATTERN

router = APIRouter(tags=["twin"])


@router.get("/twin/{studentId}", response_model=StudentTwin, responses=ERRORS)
def get_twin(
    student_id: Annotated[str, Path(alias="studentId", pattern=STUDENT_ID_PATTERN)],
    backend: KikoBackend = Depends(get_backend),
) -> StudentTwin:
    return backend.get_twin(student_id)
