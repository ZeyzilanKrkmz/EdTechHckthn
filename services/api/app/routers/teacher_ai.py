"""Öğretmen paneli AI uçları (K-030). Mantık: app/orchestration/teacher_ai.py."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.ai.teacher.context import ClassOverview, SessionSummary
from app.dependencies import get_teacher_ai
from app.orchestration.teacher_ai import (
    AssistantAskRequest,
    AssistantAskResponse,
    TeacherAIService,
)
from app.routers.common import ERRORS

router = APIRouter(prefix="/teacher", tags=["teacher-ai"])

ClassId = Annotated[str, Path(pattern=r"^cls_[a-z0-9_]+$", max_length=64)]
SessionId = Annotated[str, Path(pattern=r"^ses_[a-z0-9_]+$", max_length=64)]


@router.get("/classes/{class_id}/overview", response_model=ClassOverview, responses=ERRORS)
def class_overview(
    class_id: ClassId, svc: TeacherAIService = Depends(get_teacher_ai)
) -> ClassOverview:
    return svc.overview(class_id)


@router.post("/assistant/ask", response_model=AssistantAskResponse, responses=ERRORS)
def assistant_ask(
    req: AssistantAskRequest, svc: TeacherAIService = Depends(get_teacher_ai)
) -> AssistantAskResponse:
    return svc.ask(req)


@router.get("/sessions/{session_id}/summary", response_model=SessionSummary, responses=ERRORS)
def session_summary(
    session_id: SessionId, svc: TeacherAIService = Depends(get_teacher_ai)
) -> SessionSummary:
    return svc.summary(session_id)
