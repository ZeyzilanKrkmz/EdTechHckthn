from typing import Any

from app.models import ErrorResponse

STUDENT_ID_PATTERN = r"^stu_[a-z0-9_]+$"

ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Bulunamadı"},
    422: {"model": ErrorResponse, "description": "Geçersiz istek"},
}
