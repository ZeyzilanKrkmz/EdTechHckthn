"""Fake AI adapters (ZEYNEP-BE-02).

Placeholders until SEMRA-AI-* lands. They are NOT the real state machine or
evaluator; they are deliberately simple and deterministic. Storage fakes were
replaced by Gizem's repositories (app/repositories/). Swap these in
`app/dependencies.py`, not here.
"""

from __future__ import annotations

from app.models import (
    KikoMood,
    LearningEvidence,
    PerformanceType,
    SimulationState,
    TeacherFlag,
)
from app.orchestration.ports import EvaluationResult, KikoTurn, SimulationSession

# --------------------------------------------------------------------------- #
# AI fakes
# --------------------------------------------------------------------------- #

_DEPTH_WORDS = ("derinlik", "yükseklik", "derin")
_DENSITY_WORDS = ("yoğunluk", "yoğun")


class FakeKikoChat:
    """Keyword-based placeholder for SEMRA-AI-02/03. Never gives the answer."""

    def reply(self, session: SimulationSession, student_message: str) -> KikoTurn:
        text = student_message.lower()
        state = session.state
        if state in (SimulationState.misconception_present, SimulationState.depth_probe):
            if any(w in text for w in _DEPTH_WORDS):
                return KikoTurn(
                    "Güzel gözlem! Peki aynı derinlikte su yerine zeytinyağı olsaydı "
                    "dipteki basınç sence değişir miydi? Neden?",
                    SimulationState.density_transfer,
                    KikoMood.curious,
                    False,
                )
            return KikoTurn(
                "İki kapta suyun yüksekliği aynı. Dipteki basıncı belirleyen şey suyun "
                "miktarı mı, yoksa yüzeyden dibe olan mesafe mi olabilir?",
                SimulationState.depth_probe,
                KikoMood.thinking,
                False,
            )
        if state == SimulationState.density_transfer:
            if any(w in text for w in _DENSITY_WORDS):
                return KikoTurn(
                    "Harika bir akıl yürütme! Düşünceni öğretmenine göstermek için "
                    "değerlendirmeye hazırız.",
                    SimulationState.ready_to_evaluate,
                    KikoMood.happy,
                    False,
                )
            return KikoTurn(
                "Zeytinyağı sudan daha hafif hissettiriyor. Sıvının hangi özelliği "
                "dipteki basıncı etkiliyor olabilir?",
                SimulationState.density_transfer,
                KikoMood.thinking,
                False,
            )
        return KikoTurn(
            "Bu görevi tamamladın. Değerlendirme sonucunu bekleyelim.",
            state,
            KikoMood.happy,
            False,
        )


class FakeEvidenceEvaluator:
    """Deterministic placeholder for SEMRA-AI-04. Quote is taken verbatim from transcript."""

    def evaluate(self, session: SimulationSession) -> EvaluationResult:
        student_msgs = [m.text for m in session.transcript if m.role.value == "student"]
        resolved = session.state in (
            SimulationState.ready_to_evaluate,
            SimulationState.completed,
        )
        quote = next(
            (m for m in reversed(student_msgs) if any(w in m.lower() for w in _DENSITY_WORDS)),
            student_msgs[-1],
        )[:500]
        independent = session.performance_type is PerformanceType.independent
        evidence = LearningEvidence(
            evidence_id="ev_fake",  # backend overwrites ids; never trust the evaluator
            student_id=session.student_id,
            topic=session.topic,
            scenario_id=session.scenario_id,
            performance_type=session.performance_type,
            misconception_resolved=resolved,
            resolved_tag="sivi_basinci_kap_sekline_baglidir" if resolved else None,
            confidence_delta=35 if resolved else 0,
            student_quote=quote,
            ai_reasoning=(
                "Öğrenci kap genişliği ile derinliği ayırdı ve yoğunluğa transfer etti."
                if resolved
                else "Öğrenci henüz derinlik ve yoğunluk ilişkisini açıklamadı."
            ),
            teacher_flag=(
                TeacherFlag.ready_for_gaz_basinci
                if resolved and independent
                else TeacherFlag.needs_teacher_review
            ),
        )
        return EvaluationResult(evidence=evidence, fallback_used=False)
