"""Kiko cevap üreticisi: LLM → çıktı denetimi → (ihlalde) sıradaki sağlayıcı → deterministik.

Durum makinesi (AI-03) niyeti seçer, bu sınıf o niyet için metni üretir. Denetimden geçmeyen
LLM çıktısı `AIInvalidOutputError` sayılır ve `run_with_fallback` zincirinde sıradaki adıma
geçilir. Loglarda yalnız ihlal kodları bulunur, metin bulunmaz.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.ai.config import AISettings
from app.ai.errors import AIInvalidOutputError
from app.ai.fallback import run_with_fallback
from app.ai.kiko_guard import Violation, check_reply, repair_reply, strip_role_prefix
from app.ai.kiko_prompt import SCRIPTED_INTENTS, ReplyIntent, build_messages
from app.ai.kiko_replies import MOODS, ORDERED_INTENTS, deterministic_reply, ordered_reply
from app.ai.provider import LLMProvider
from app.models import ChatMessage, ChatRole, KikoMood

if TYPE_CHECKING:
    from app.simulation.scenarios import ScenarioSpec

log = logging.getLogger("kiko.ai.composer")

CHAT_TEMPERATURE = 0.7  # ölçümdeki v2 ayarı
CHAT_MAX_TOKENS = 200
SCRIPTED = "scripted"


class GuardRejectedError(AIInvalidOutputError):
    """LLM cevap verdi ama Sokratik kurallar denetiminden geçmedi."""

    def __init__(self, violations: Sequence[Violation]) -> None:
        super().__init__("Kiko cevabı kural denetiminden geçmedi.")
        self.violations = tuple(violations)


@dataclass(frozen=True)
class ComposedReply:
    text: str
    mood: KikoMood
    fallback_used: bool
    source: str  # "primary" | "cloud" | "deterministic" | "scripted"


class KikoReplyComposer:
    def __init__(self, settings: AISettings, providers: Sequence[LLMProvider]) -> None:
        self._settings = settings
        self._providers = tuple(providers)

    def compose(
        self,
        intent: ReplyIntent,
        *,
        transcript: Sequence[ChatMessage],
        student_message: str,
        variant_key: str,
        scenario: ScenarioSpec | None = None,
    ) -> ComposedReply:
        """`variant_key` deterministik yedeğin seçimini sabitler (örn. "ses_x:3").

        `scenario` yoksa Derin Deniz metinleri kullanılır.
        """
        overrides = scenario.replies if scenario else None
        previous_kiko = [m.text for m in transcript if m.role is ChatRole.kiko]
        last_kiko = previous_kiko[-1:]
        if intent in SCRIPTED_INTENTS:
            # Sabit metin tasarım gereği; model hatası değil → fallback_used=False (K-011).
            text = (
                ordered_reply(intent, previous_kiko, overrides)
                if intent in ORDERED_INTENTS
                else deterministic_reply(intent, variant_key, avoid=last_kiko, overrides=overrides)
            )
            return ComposedReply(
                text=text,
                mood=MOODS[intent],
                fallback_used=False,
                source=SCRIPTED,
            )

        messages = build_messages(intent, transcript, student_message, scenario)

        def ask(provider: LLMProvider) -> Callable[[], str]:
            def _call() -> str:
                text = provider.chat(
                    messages, temperature=CHAT_TEMPERATURE, max_tokens=CHAT_MAX_TOKENS
                )
                text = strip_role_prefix(text)
                violations = check_reply(text, intent, previous_kiko, scenario)
                if violations:
                    # S2-01: biçim hatası onarılabiliyorsa modelin kendi metni kullanılır.
                    repaired = repair_reply(text, intent)
                    if repaired != text.strip() and not check_reply(
                        repaired, intent, previous_kiko, scenario
                    ):
                        log.info(
                            "kiko_guard_repaired provider=%s intent=%s violations=%s",
                            provider.name,
                            intent.value,
                            ",".join(v.value for v in violations),
                        )
                        return repaired
                    log.warning(
                        "kiko_guard_rejected provider=%s intent=%s violations=%s",
                        provider.name,
                        intent.value,
                        ",".join(v.value for v in violations),
                    )
                    raise GuardRejectedError(violations)
                return text.strip()

            return _call

        outcome = run_with_fallback(
            self._settings,
            operation=f"chat:{intent.value}",
            attempts=[(p.name, ask(p)) for p in self._providers],
            deterministic=lambda: deterministic_reply(
                intent, variant_key, avoid=last_kiko, overrides=overrides
            ),
        )
        return ComposedReply(
            text=outcome.value,
            mood=MOODS[intent],
            fallback_used=outcome.fallback_used,
            source=outcome.source,
        )
