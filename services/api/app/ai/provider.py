"""AI'ın iç provider sınırı.

Kiko servisleri (AI-02/03/04) yalnız bu Protocol'ü görür. Ollama, bulut ya da
testlerdeki sahte provider aynı arayüzü uygular. Provider'ın döndürdüğü metin
güvenilmez girdidir (AGENTS §11): çağıran taraf her zaman doğrular.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class LLMMessage:
    role: Role
    content: str


class LLMProvider(Protocol):
    @property
    def name(self) -> str:
        """Loglarda görünen sağlayıcı adı (ör. 'primary', 'cloud'). İçerik değildir."""
        ...

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> str:
        """Asistan metnini döndürür.

        Hatalar: AITimeoutError, AIUnavailableError, AIInvalidOutputError.
        `json_schema` verilirse provider yapılandırılmış çıktı ister; yine de
        dönen metin çağıran tarafından Pydantic ile doğrulanmalıdır.
        """
        ...
