"""Kiko AI katmanı (Semra).

Sınır kuralı (AGENTS §11, SEMRA-AI-01): bu paket DB'ye, repository'lere, HTTP route'larına
veya FastAPI'ye erişmez. Yalnız `app.models` (kontrat) ve `app.orchestration.ports`
(entegrasyon arayüzü) import edilir. `tests/ai/test_architecture.py` bunu zorlar.
"""

from app.ai.config import AISettings, LLMEndpoint
from app.ai.errors import (
    AIConfigError,
    AIError,
    AIInvalidOutputError,
    AITimeoutError,
    AIUnavailableError,
)
from app.ai.fallback import Outcome, run_with_fallback
from app.ai.openai_compat import OpenAICompatProvider
from app.ai.provider import LLMMessage, LLMProvider

__all__ = [
    "AIConfigError",
    "AIError",
    "AIInvalidOutputError",
    "AISettings",
    "AITimeoutError",
    "AIUnavailableError",
    "LLMEndpoint",
    "LLMMessage",
    "LLMProvider",
    "OpenAICompatProvider",
    "Outcome",
    "run_with_fallback",
]
