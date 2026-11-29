"""OYSS kazanım uçları (contract 2.1). Routes hold no business rules: OyssService does."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Path, Query, Request, UploadFile

from app.errors import DomainError
from app.models import (
    ClassOutcomesResponse,
    CreateStudentRequest,
    CreateStudentResponse,
    ErrorCode,
    ExamConfirmResponse,
    ExamPreviewResponse,
    StudentOutcomesResponse,
)
from app.orchestration.oyss_service import OyssService
from app.oyss.analysis import DEFAULT_THRESHOLD
from app.oyss.parser import MAX_FILE_BYTES
from app.routers.common import ERRORS, STUDENT_ID_PATTERN

router = APIRouter(tags=["oyss"])
CLASS_ID_PATTERN = r"^cls_[a-z0-9_]+$"
EXAM_ID_PATTERN = r"^exm_[a-z0-9]+$"
CONFLICT = {409: ERRORS[422] | {"description": "Çakışma"}}


def get_oyss(request: Request) -> OyssService:
    service = request.app.state.backend.p.oyss
    if service is None:  # a backend built without OYSS ports
        raise DomainError(ErrorCode.db_unavailable, "OYSS servisi bu kurulumda yok.")
    return service


async def _read(files: list[UploadFile]) -> list[tuple[str, bytes]]:
    # Bounded read: anything above the limit is rejected by the parser as "too large".
    return [((f.filename or "dosya.xlsx")[:255], await f.read(MAX_FILE_BYTES + 1)) for f in files]


@router.post("/teacher/exams/preview", response_model=ExamPreviewResponse, responses=ERRORS)
async def preview(
    class_id: Annotated[str, Form(pattern=CLASS_ID_PATTERN)],
    files: Annotated[list[UploadFile], File(description="MEB OYS öğrenci raporları (.xlsx)")],
    oyss: OyssService = Depends(get_oyss),
) -> ExamPreviewResponse:
    """Nothing is stored. Each row carries the file's sha256 for the confirm step."""
    return oyss.preview(class_id, await _read(files))


@router.post("/teacher/exams/confirm", response_model=ExamConfirmResponse, responses=ERRORS)
async def confirm(
    class_id: Annotated[str, Form(pattern=CLASS_ID_PATTERN)],
    files: Annotated[list[UploadFile], File()],
    sha256: Annotated[list[str], Form(description="Önizlemedeki sha256, dosyalarla aynı sırada")],
    oyss: OyssService = Depends(get_oyss),
) -> ExamConfirmResponse:
    """The same files are re-sent; the server re-reads them. Client scores are never accepted."""
    return oyss.confirm(class_id, await _read(files), sha256)


@router.get(
    "/teacher/students/{student_id}/outcomes",
    response_model=StudentOutcomesResponse,
    responses=ERRORS,
)
def student_outcomes(
    student_id: Annotated[str, Path(pattern=STUDENT_ID_PATTERN)],
    oyss: OyssService = Depends(get_oyss),
) -> StudentOutcomesResponse:
    return oyss.student_outcomes(student_id)


@router.get(
    "/teacher/classes/{class_id}/outcomes", response_model=ClassOutcomesResponse, responses=ERRORS
)
def class_outcomes(
    class_id: Annotated[str, Path(pattern=CLASS_ID_PATTERN)],
    exam_id: Annotated[str | None, Query(pattern=EXAM_ID_PATTERN)] = None,
    threshold: Annotated[int, Query(ge=0, le=100)] = DEFAULT_THRESHOLD,
    oyss: OyssService = Depends(get_oyss),
) -> ClassOutcomesResponse:
    return oyss.class_outcomes(class_id, exam_id, threshold)


@router.post(
    "/students", response_model=CreateStudentResponse, status_code=201, responses=ERRORS | CONFLICT
)
def create_student(
    body: CreateStudentRequest, oyss: OyssService = Depends(get_oyss)
) -> CreateStudentResponse:
    return oyss.create_student(body)
