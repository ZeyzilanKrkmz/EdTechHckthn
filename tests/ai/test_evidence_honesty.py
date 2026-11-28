"""SEMRA-AI-06: kanıtın dürüstlüğü (analiz raporu Ş4–Ş6, kararlar K-013, K-014).

Senaryo kimlikleri analiz raporundakilerle aynıdır (worklog ANALİZ-01):
S1 kendi açıklamasıyla, S2 ipucuna dayanarak, S3 iki anahtar kelime, S8 AGENTS.md'nin kanonik
alıntısı, S9 yanılgıyı geri almadan anahtar kelime.
"""

from collections.abc import Mapping, Sequence
from dataclasses import replace

import pytest
from app.ai.config import AISettings
from app.ai.errors import AIConfigError, AIInvalidOutputError
from app.ai.evaluator import StructuredEvidenceEvaluator
from app.ai.kiko_composer import KikoReplyComposer
from app.ai.kiko_prompt import ReplyIntent
from app.ai.provider import LLMMessage
from app.dependencies import build_backend
from app.errors import DomainError
from app.models import (
    LearningEvidence,
    PerformanceType,
    SimulationChatRequest,
    SimulationEvaluateRequest,
    SimulationState,
    TeacherFlag,
    Topic,
)
from app.orchestration.ports import SimulationSession
from app.orchestration.services import KikoBackend
from app.simulation.chat import SimulationChatService
from app.simulation.state_machine import next_turn

MOCK = AISettings.from_env({"MOCK_MODE": "true"})
# K-013 tam hâli: backend tür düşürmeye izin verince Zeynep'in PR'ında açılır.
DOWNGRADE = AISettings.from_env({"MOCK_MODE": "true", "EVIDENCE_HINT_DOWNGRADE": "true"})
LIVE_ENV = {"LLM_MODEL": "test", "LLM_BASE_URL": "http://localhost"}

S1 = [
    "Başlayalım!",
    "Geniş kapta daha çok su var.",
    "Belki derinlik önemlidir.",
    "Derinlik aynı olduğu için basınç aynı.",
    "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
]
S2 = [
    "Başlayalım!",
    "Geniş tankta daha çok su var, o yüzden basınç daha fazla.",
    "Bilmiyorum.",
    "Bilmiyorum, sen söyle.",
    "Yükseklikleri aynı.",
    "Bilmiyorum.",
    "Tuzlu su daha ağır, o yüzden basınç daha fazla.",
]
S3 = ["Başlayalım!", "derinlik önemli", "yoğunluk önemli"]
S8 = [
    "Başlayalım!",
    "Kap şekli değil, derinlik ve yoğunluk önemlidir.",
    "Kap şekli değil, derinlik ve yoğunluk önemlidir.",
]
S9 = [
    "Başlayalım!",
    "Derinlik aynı ama geniş tankta su daha çok olduğu için orada basınç daha fazla.",
    "Derinlik önemli.",
    "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
]
TWO_PROBES = [
    "Başlayalım!",
    "Belki derinlik önemlidir.",
    "Derinlik olabilir ama emin değilim.",
    "Derinlik aynı olduğu için basınç aynı.",
    "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
]


def mock_backend(evaluator_settings: AISettings = MOCK) -> KikoBackend:
    return KikoBackend(
        replace(
            build_backend().p,
            chat=SimulationChatService(KikoReplyComposer(MOCK, [])),
            evaluator=StructuredEvidenceEvaluator(evaluator_settings, []),
        )
    )


def chat(
    backend: KikoBackend, messages: Sequence[str], scenario: str = "derin_deniz_baraj_01"
) -> SimulationSession:
    session_id = None
    for text in messages:
        session_id = backend.chat(
            SimulationChatRequest(
                student_id="stu_ece_8a", session_id=session_id, scenario_id=scenario, message=text
            )
        ).session_id
    assert session_id is not None
    session = backend.p.sessions.get(session_id)
    assert session is not None
    return session


def evidence(
    messages: Sequence[str],
    scenario: str = "derin_deniz_baraj_01",
    settings: AISettings = DOWNGRADE,
) -> LearningEvidence:
    """Evaluator'ın önerisi; backend doğrulaması ve twin yazımı olmadan."""
    session = chat(mock_backend(), messages, scenario)
    return StructuredEvidenceEvaluator(settings, []).evaluate(session).evidence


# ---- Ş4: sohbet ve evaluator tek "doğru" tanımı ---------------------------------------------


def test_bare_density_keyword_does_not_finish_the_simulation() -> None:
    assert next_turn(SimulationState.density_transfer, "yoğunluk önemli").intent is (
        ReplyIntent.hint_density
    )


@pytest.mark.parametrize("messages", [S1, S2, S3, S8, S9, TWO_PROBES])
def test_kiko_wrap_up_and_evaluator_resolution_always_agree(messages: list[str]) -> None:
    session = chat(mock_backend(), messages)
    wrapped_up = session.state is SimulationState.ready_to_evaluate
    resolved = StructuredEvidenceEvaluator(MOCK, []).evaluate(session).evidence
    assert resolved.misconception_resolved is wrapped_up


@pytest.mark.parametrize(
    "message",
    [
        "Yoğunluk önemli, derinlik önemsiz.",
        "Yoğunluk önemli, derinlik farketmez.",
        "Derinlik az olsa da yoğunluk önemli.",
        "yoğunluk önemli ama derinlik etkilemez",
    ],
)
def test_density_rule_that_dismisses_depth_does_not_finish(message: str) -> None:
    assert next_turn(SimulationState.density_transfer, message).intent is (ReplyIntent.hint_density)


def test_message_after_wrap_up_sends_evidence_to_review_by_design() -> None:
    """Bilinen istisna: değerlendirmeden önce yeni mesaj = olası geri çekme (UI engelliyor)."""
    session = chat(mock_backend(), [*S1, "Tamam."])
    assert session.state is SimulationState.ready_to_evaluate
    ev = StructuredEvidenceEvaluator(MOCK, []).evaluate(session).evidence
    assert not ev.misconception_resolved
    assert "geri çekme" in ev.ai_reasoning


def test_long_answers_still_complete_with_a_contiguous_quote() -> None:
    pad = " Bunu deneyle de gördük ve not ettik." * 14
    depth = "Derinlik aynı olduğu için basınç aynı." + pad
    density = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek." + pad
    assert len(depth) > 500
    assert len(density) > 500
    backend = mock_backend()
    session = chat(backend, ["Başlayalım!", depth, density])
    assert session.state is SimulationState.ready_to_evaluate
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session.session_id)
    )
    assert result.evidence.misconception_resolved
    assert len(result.evidence.student_quote) <= 500
    assert result.evidence.student_quote in depth


def test_agents_canonical_quote_now_produces_resolved_evidence() -> None:
    ev = evidence(S8)
    assert ev.misconception_resolved
    assert ev.confidence_delta == 35


# ---- Ş5: ipucu alan oturum destekli kanıt (K-013) --------------------------------------------


def test_own_explanation_stays_independent_and_ready_for_next_topic() -> None:
    ev = evidence(S1)
    assert ev.performance_type is PerformanceType.independent
    assert ev.teacher_flag is TeacherFlag.ready_for_gaz_basinci


@pytest.mark.parametrize("messages", [S2, TWO_PROBES])
def test_hinted_session_is_recorded_as_assisted(messages: list[str]) -> None:
    ev = evidence(messages)
    assert ev.misconception_resolved
    assert ev.performance_type is PerformanceType.assisted
    assert ev.confidence_delta == 35
    assert ev.teacher_flag is TeacherFlag.needs_teacher_review
    assert "ipucu" in ev.ai_reasoning or "yönlendirici" in ev.ai_reasoning
    assert "destekli" in ev.ai_reasoning


@pytest.mark.parametrize("messages", [S2, TWO_PROBES])
def test_without_downgrade_flag_hinted_session_stays_backend_compatible(
    messages: list[str],
) -> None:
    """Geçiş (bayrak kapalı): tür korunur, backend kabul eder; öğretmen incelemesi istenir."""
    backend = mock_backend()  # varsayılan ayar: EVIDENCE_HINT_DOWNGRADE kapalı
    session = chat(backend, messages)
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session.session_id)
    )
    assert result.evidence.performance_type is PerformanceType.independent
    assert result.evidence.teacher_flag is TeacherFlag.needs_teacher_review
    assert "öğretmen değerlendirmeli" in result.evidence.ai_reasoning


def test_misconception_voiced_after_correction_is_not_called_earlier() -> None:
    messages = [
        "Başlayalım!",
        "Derinlik aynı olduğu için basınç aynı.",
        "Geniş tankta basınç daha fazla.",
        "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    ]
    assert "Önce yanılgıyı" not in evidence(messages).ai_reasoning


class Echo:
    """LLM gibi davranır: verilen JSON'u döndürür."""

    name = "primary"

    def __init__(self, raw: str) -> None:
        self.raw = raw

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 0,
    ) -> str:
        return self.raw


def test_model_cannot_upgrade_a_hinted_session_to_independent() -> None:
    session = chat(mock_backend(), S2)
    honest = StructuredEvidenceEvaluator(DOWNGRADE, []).evaluate(session).evidence
    claim = honest.model_copy(
        update={
            "performance_type": PerformanceType.independent,
            "teacher_flag": TeacherFlag.ready_for_gaz_basinci,
        }
    )
    strict = AISettings.from_env(
        {
            **LIVE_ENV,
            "STRICT_AI": "true",
            "EVALUATOR_LLM": "true",
            "EVIDENCE_HINT_DOWNGRADE": "true",
        }
    )
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(strict, [Echo(claim.model_dump_json())]).evaluate(session)


@pytest.mark.xfail(
    strict=True,
    raises=DomainError,
    reason="Backend yalnız independent→assisted düşürmeye izin verene kadar (CROSS_TEAM_REQUEST, "
    "Zeynep): _ground_evidence performance_type farkını reddediyor. Geçtiğinde xfail kaldırılır.",
)
def test_hinted_session_through_backend_keeps_independent_score() -> None:
    backend = mock_backend(DOWNGRADE)
    session = chat(backend, S2)
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session.session_id)
    )
    mastery = result.twin.topic_mastery[Topic.sivi_basinci]
    assert result.evidence.performance_type is PerformanceType.assisted
    assert mastery.independent_score == 35


def test_own_explanation_through_backend_still_reaches_70() -> None:
    backend = mock_backend()
    session = chat(backend, S1)
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session.session_id)
    )
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 70


# ---- Ş6: doğru alıntı ve olgusal gerekçe -----------------------------------------------------


def test_quote_shows_the_sentence_that_corrected_the_misconception() -> None:
    assert evidence(S1).student_quote == "Derinlik aynı olduğu için basınç aynı."


def test_reasoning_is_different_for_different_conversations() -> None:
    reasons = {evidence(m).ai_reasoning for m in (S1, S2, S9)}
    assert len(reasons) == 3


def test_reasoning_states_facts_from_the_transcript() -> None:
    s1 = evidence(S1).ai_reasoning
    assert "4 cevap" in s1
    assert "3. cevabında" in s1  # "Derinlik aynı…" 4 cevabın 3.'sü
    assert "ipucu sorusu kullanılmadı" in s1
    s9 = evidence(S9).ai_reasoning
    assert "yanılgıyı 1 kez dile getirdi" in s9
    assert "öğretmen" in s1
    assert "öğretmen" in s9


def test_unresolved_hinted_session_keeps_session_type_so_backend_accepts_it() -> None:
    backend = mock_backend()
    session = chat(backend, S3)  # yoğunluk ipucu aldı ama çözmedi
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session.session_id)
    )
    assert result.evidence.performance_type is PerformanceType.independent
    assert result.evidence.confidence_delta == 0
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 35


def test_unresolved_reasoning_tells_the_teacher_what_is_missing() -> None:
    ev = evidence(S3)
    assert not ev.misconception_resolved
    assert "Derinlik açıklaması: 1. cevap" in ev.ai_reasoning
    assert "Yoğunluk açıklaması: yok" in ev.ai_reasoning


def test_scenario_defined_assisted_task_is_explained() -> None:
    ev = evidence(S1, scenario="derin_deniz_destekli_01")
    assert ev.performance_type is PerformanceType.assisted
    assert "destekli" in ev.ai_reasoning


# ---- K-014: LLM evaluator demoda kapalı --------------------------------------------------------


class Counting(Echo):
    def __init__(self) -> None:
        super().__init__("{}")
        self.calls = 0

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 0,
    ) -> str:
        self.calls += 1
        return self.raw


def test_llm_evaluator_is_off_by_default_and_never_waits_for_the_model() -> None:
    settings = AISettings.from_env(LIVE_ENV)
    assert not settings.evaluator_llm
    provider = Counting()
    result = StructuredEvidenceEvaluator(settings, [provider]).evaluate(chat(mock_backend(), S1))
    assert provider.calls == 0
    assert not result.fallback_used  # tasarım gereği kural tabanlı; yedek değil
    assert result.evidence.confidence_delta == 35


def test_evaluator_llm_flag_is_read_from_env() -> None:
    assert AISettings.from_env({**LIVE_ENV, "EVALUATOR_LLM": "true"}).evaluator_llm
    with pytest.raises(AIConfigError):
        AISettings.from_env({**LIVE_ENV, "EVALUATOR_LLM": "belki"})
