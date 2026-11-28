"""Repository'lerin fırlattığı domain hataları. Mesajlar veri içermez."""

from app.errors import DomainError, NotFoundError
from app.models import ErrorCode


def conflict(message: str = "Kayıt mevcut veriyle çakışıyor.") -> DomainError:
    return DomainError(ErrorCode.conflict, message)


def unavailable() -> DomainError:
    return DomainError(ErrorCode.db_unavailable, "Veritabanına erişilemiyor.")


def session_missing() -> NotFoundError:
    return NotFoundError("Simülasyon oturumu bulunamadı.")


def twin_missing() -> NotFoundError:
    return NotFoundError("Öğrenci bulunamadı.")
