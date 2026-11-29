"""S1 (yol haritası 29.11): öğretmen kartı somut bir sonraki adım içerir.

Her durum transcript olgusundan seçilir; öğrenciye söylemediği bir şey atfedilmez ve
kontrat sınırı (ai_reasoning ≤ 1000) aşılmaz.
"""

from __future__ import annotations

import pytest
from app.ai.config import AISettings
from app.ai.evaluator import build_evidence_evaluator
from app.models import (
    ChatMessage,
    ChatRole,
    LearningEvidence,
    PerformanceType,
    SimulationState,
    Topic,
)
from app.orchestration.ports import SimulationSession
from app.simulation.state_machine import next_turn

DEPTH_OK = "Derinlik aynı olduğu için basınç aynı."
DENSITY_OK = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."


def _evaluate(messages: list[str], *, scenario: str = "derin_deniz_baraj_01") -> LearningEvidence:
    state = SimulationState.misconception_present
    transcript: list[ChatMessage] = []
    for text in ["Başlayalım!", *messages]:
        transcript.append(ChatMessage(role=ChatRole.student, text=text))
        state = next_turn(state, text).state
        transcript.append(ChatMessage(role=ChatRole.kiko, text="Peki?"))
    performance = (
        PerformanceType.assisted
        if scenario.endswith("destekli_01")
        else PerformanceType.independent
    )
    session = SimulationSession(
        session_id="ses_next_step",
        student_id="stu_ece_8a",
        scenario_id=scenario,
        topic=Topic.sivi_basinci,
        performance_type=performance,
        state=state,
        transcript=transcript,
    )
    evaluator = build_evidence_evaluator(AISettings.from_env({"MOCK_MODE": "true"}))
    return evaluator.evaluate(session).evidence


CASES = {
    "bagimsiz": ([DEPTH_OK, DENSITY_OK], "farklı bir bağlamda ipucusuz"),
    "yogunluk_ipucu": ([DEPTH_OK, "Aynıdır herhalde.", DENSITY_OK], "yoğunluk karşılaştırmasını"),
    "derinlik_ipucu": (
        ["Derinlik önemli olabilir.", "Derinlik önemli olabilir.", DEPTH_OK, DENSITY_OK],
        "derinlik karşılaştırmasını",
    ),
    "derinlik_yok": (["Geniş tankta daha çok su var."], "neyi sabit tutacağını"),
    "yogunluk_yok": ([DEPTH_OK, "Aynıdır herhalde."], "tatlı ve tuzlu su için"),
    "geri_cekme": ([DEPTH_OK, DENSITY_OK, "Yok aslında geniş olanda fazla."], "son mesajını"),
}


@pytest.mark.parametrize(("messages", "expected"), list(CASES.values()), ids=list(CASES))
def test_teacher_card_has_one_concrete_next_step(messages: list[str], expected: str) -> None:
    reasoning = _evaluate(messages).ai_reasoning
    assert reasoning.count("Sonraki adım:") == 1
    assert expected in reasoning.split("Sonraki adım:")[1]
    assert len(reasoning) <= 1000


def test_supported_answer_names_the_stage_where_help_was_needed() -> None:
    reasoning = _evaluate([DEPTH_OK, "Aynıdır herhalde.", DENSITY_OK]).ai_reasoning
    facts, step = reasoning.split("Sonraki adım:")
    assert "yoğunluk ipucu" in facts  # hangi aşamada yardım alındı
    assert "ipucu vermeden" in step  # sonra ipucusuz yeni deneme


def test_assisted_task_next_step_asks_for_an_independent_check() -> None:
    reasoning = _evaluate([DEPTH_OK, DENSITY_OK], scenario="derin_deniz_destekli_01").ai_reasoning
    assert "bağımsız bir görevde" in reasoning.split("Sonraki adım:")[1]


def test_next_step_never_claims_unobserved_learning_or_attributes_kikos_guess() -> None:
    for messages, _ in CASES.values():
        reasoning = _evaluate(messages).ai_reasoning.lower()
        for forbidden in ("videoyu izle", "ustalaştı", "kesin öğrendi", "kabın şekline bağlı"):
            assert forbidden not in reasoning


# ---- AI-08 (K-019): kolay ipucu ve kural anlatımı da sonraki adıma yansır (denetci-17) ------
B = "Bilmiyorum."
LADDER = {
    "derinlikte_kolay_ipucu": ([B, B, B, DEPTH_OK, DENSITY_OK], ["derinlik karşılaştırmasını"]),
    "derinlikte_anlatim": ([B] * 5 + [DEPTH_OK, DENSITY_OK], ["derinlik karşılaştırmasını"]),
    "iki_asamada_destek": (
        [B] * 5 + [DEPTH_OK] + [B] * 5 + [DENSITY_OK],
        ["derinlik karşılaştırmasını", "yoğunluk karşılaştırmasını"],
    ),
}


@pytest.mark.parametrize(("messages", "expected"), list(LADDER.values()), ids=list(LADDER))
def test_stuck_ladder_support_names_the_stage_in_next_step(
    messages: list[str], expected: list[str]
) -> None:
    reasoning = _evaluate(messages).ai_reasoning
    step = reasoning.split("Sonraki adım:")[1]
    assert not step.lstrip().startswith(";")  # boş destek listesi yok
    for part in expected:
        assert part in step
    assert len(reasoning) <= 1000
