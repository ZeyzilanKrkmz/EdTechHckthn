"""AI katmanı hata sınıfları.

Her hata, kontrattaki `ErrorCode` değerini taşır. Backend bunu tek satırla
`DomainError(exc.code, exc.message)` olarak çevirir. AI katmanı FastAPI'ye bağlı değildir.
Hata mesajları asla öğrenci metni, prompt veya model çıktısı içermez (AGENTS §11).
"""

from __future__ import annotations

from typing import ClassVar

from app.models import ErrorCode


class AIError(Exception):
    """AI katmanındaki tüm beklenen hataların tabanı."""

    code: ClassVar[ErrorCode] = ErrorCode.ai_unavailable

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AIConfigError(AIError):
    """Eksik veya geçersiz AI yapılandırması (env)."""

    code = ErrorCode.ai_unavailable


class AIUnavailableError(AIError):
    """Provider'a ulaşılamadı veya provider hata döndürdü."""

    code = ErrorCode.ai_unavailable


class AITimeoutError(AIError):
    """Provider zaman aşımına uğradı."""

    code = ErrorCode.ai_timeout


class AIInvalidOutputError(AIError):
    """Provider yanıt verdi ama çıktı beklenen biçimde değil."""

    code = ErrorCode.ai_invalid_output
