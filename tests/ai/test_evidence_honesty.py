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
    # "Yükseklikleri aynı." artık açıklama sayılmıyor (verilen bilgiyi tekrar; PR #10 incelemesi).
    "İkisinin de yüksekliği aynı, o yüzden basınç da aynı.",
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
    # "derinlik önemli" kısa ve basınçsız: açıklama sayılmaz (PR #10 incelemesi).
    assert "Derinlik açıklaması: yok" in ev.ai_reasoning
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


# ---- PR #10 incelemesi (Gizem): doğal doğrular ve kelime yığını --------------------------------


@pytest.mark.parametrize(
    ("depth", "density"),
    [
        (
            "Ne kadar derine inersek o kadar çok basınç olur.",
            "Tuzlu su daha ağır olduğundan daha çok bastırır.",
        ),
        (
            "Genişlik fark etmez, önemli olan derinlik.",
            "Yoğunluğu fazla olan sıvı daha çok basınç yapar.",
        ),
    ],
)
def test_reviewer_natural_answers_complete_independently(depth: str, density: str) -> None:
    backend = mock_backend()
    session = chat(backend, ["Başlayalım!", depth, density])
    assert session.state is SimulationState.ready_to_evaluate
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session.session_id)
    )
    assert result.evidence.performance_type is PerformanceType.independent
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 70


def test_correct_prediction_without_reason_gets_a_why_question_not_a_hint() -> None:
    turn = next_turn(SimulationState.density_transfer, "Tuzlu suda daha fazla olur.")
    assert turn.intent is ReplyIntent.ask_density_reason
    assert turn.state is SimulationState.density_transfer
    ev = evidence(
        [
            "Başlayalım!",
            "Aynı derinlikte oldukları için basınçları aynı.",
            "Tuzlu suda daha fazla olur.",
            "Çünkü tuzlu su daha yoğun, o yüzden dipteki basınç daha fazla.",
        ]
    )
    assert ev.misconception_resolved
    assert ev.performance_type is PerformanceType.independent  # "neden?" ipucu sayılmaz
    assert ev.teacher_flag is TeacherFlag.ready_for_gaz_basinci


@pytest.mark.parametrize(
    ("state", "message"),
    [
        (SimulationState.depth_probe, "derinlik önemli"),
        (SimulationState.depth_probe, "Yükseklikleri aynı."),
        (SimulationState.density_transfer, "tuzlu yoğun basınç fazla"),
    ],
)
def test_keyword_piles_do_not_advance(state: SimulationState, message: str) -> None:
    assert next_turn(state, message).state is state


# ---- PR #10 düzeltmelerinin denetimi: yeni kurallar yeni yanlış kabul açmamalı ---------------

DEPTH_WRONG_OR_BARE = [
    "Ne kadar derin olursa o kadar çok su olur.",  # yanılgının kendisi
    "Ne kadar yüksek olursa o kadar fazla su olur.",
    "Ne kadar derin olursa o kadar çok basınç oluşmaz.",
    "Ne kadar derin olursa o kadar az basınç olur.",
    "Bence derinlik çok önemli.",
    "derinlik önemli bence yani",
    "Derinlikleri aynı.",  # verilen bilginin tekrarı (K-017)
    "Su seviyesi aynı.",
]
DENSITY_WRONG = [
    "Yoğunluğu fazla olan sıvı daha çok basınç yapmaz.",
    "Yoğunluğu fazla olan sıvı daha çok basınç uygulamaz.",
    "Yoğunluğu fazla olan sıvı daha çok basınç oluşturmaz.",
    "Yoğunluğu fazla olan sıvı daha çok basınç yapmıyor.",
    "Yoğunluğu fazla olan sıvı daha çok basınç yapar diyorlar ama bence yanlış.",
    "Yoğunluğu fazla olan tatlı su daha çok basınç yapar.",
    "Yoğunluğu fazla olan zeytinyağı daha çok basınç yapar.",
    "Yoğunluğu fazla olan sıvı daha az basınç yapar.",
    "Tuzlu su daha az yoğun olduğu için basınç daha fazla.",
    "Tuzlu su daha yoğun olduğu için basınç daha fazla olmuyor.",
    "tuzlu yoğun daha basınç fazla",
]
NOT_A_PREDICTION = [
    "Tuzlu suda daha fazla olmuyor.",
    "Tuzlu su daha hafif olduğu için basınç daha fazla.",
    "Tuzlu su daha çok yer kaplar.",
    "Tuzlu su daha fazla su demek.",
]


@pytest.mark.parametrize("message", DEPTH_WRONG_OR_BARE)
def test_wrong_or_bare_depth_answers_do_not_advance(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is SimulationState.depth_probe


@pytest.mark.parametrize("message", DENSITY_WRONG)
def test_wrong_density_answers_do_not_finish(message: str) -> None:
    assert next_turn(SimulationState.density_transfer, message).state is (
        SimulationState.density_transfer
    )


@pytest.mark.parametrize("message", NOT_A_PREDICTION)
def test_non_predictions_get_the_hint_path_not_a_why_question(message: str) -> None:
    assert next_turn(SimulationState.density_transfer, message).intent is (ReplyIntent.hint_density)


@pytest.mark.parametrize(
    "message",
    ["Derinliğe bağlı.", "Derinlik belirler.", "Yükseklik belirler.", "Basınç derinliğe bağlıdır."],
)
def test_short_rule_statements_still_advance(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is (
        SimulationState.density_transfer
    )


@pytest.mark.parametrize(
    "message",
    [
        "Tuzlu su yoğun, basınç fazla.",
        "Tuzlu suyun yoğunluğu fazla, basıncı da fazla.",
        "Tuzlu su ağır, basınç fazla.",
    ],
)
def test_comma_linked_claim_and_reason_still_finish(message: str) -> None:
    assert next_turn(SimulationState.density_transfer, message).state is (
        SimulationState.ready_to_evaluate
    )


def test_misconception_then_bare_keyword_is_no_longer_resolved() -> None:
    """S9: yanılgıyı savunup "Derinlik önemli." diyen öğrenci artık +35 almıyor."""
    ev = evidence(S9)
    assert not ev.misconception_resolved
    assert ev.confidence_delta == 0


@pytest.mark.parametrize(
    "reply",
    [
        "Tuzlu su ile tatlı sudan hangisi daha ağır sence?",
        "Tuzlu suyun ağırlığı mı fark yaratıyor sence?",
        "Haklı olabilirsin! Peki tuzlu suda neden öyle olsun?",
        "Güzel tahmin! Tuzlu suda neden öyle olsun?",
        "Tuzlu suda basınç daha fazla, peki neden?",
        "Tuzlu suyun yoğunluğu mu etkiliyor sence?",
    ],
)
def test_why_question_cannot_carry_a_hint_or_approval(reply: str) -> None:
    from app.ai.kiko_guard import check_reply

    assert check_reply(reply, ReplyIntent.ask_density_reason)


@pytest.mark.parametrize("reply", ["Neden öyle düşündün?", "Sence tuzlu suda neden böyle olur?"])
def test_plain_why_question_passes_the_guard(reply: str) -> None:
    from app.ai.kiko_guard import check_reply

    assert check_reply(reply, ReplyIntent.ask_density_reason) == []


# ---- 2. tur denetim: olumsuzlama bağlamı (doğal düzeltmeler engellenmemeli) ----------------

DEPTH_CORRECTIONS_WITH_NEGATION = [
    "Derinlikleri aynı olduğu için basınç değişmez.",
    "Derinlikler aynı olduğu için basınç değişmiyor.",
    "Bu yanlış, basınç derinliğe bağlı.",
    "Yanlış düşünüyorsun Kiko, basınç derinliğe bağlı.",
    "Katılmıyorum, basınç derinliğe bağlı.",
    "Sanmıyorum, basınç derinliğe bağlı.",
    "Kabın şekli ne olursa olsun basınç değişmez, derinliğe bağlı.",
    "Basınç derinliğe bağlı, kabın büyüklüğü bir şey değiştirmez.",
    "Kabın genişliği basıncı değiştirmez, sadece derinlik önemli.",
    "Genişlik fark etmez, önemli olan derinlik.",
]
DENSITY_WITH_COMPARED_LIQUID = [
    "Tuzlu su daha yoğun olduğu için basınç daha fazla, tatlı su bu kadar basınç yapmaz.",
    "Tuzlu su daha yoğun olduğu için basınç daha fazla, tatlı su o kadar bastırmaz.",
    "Tuzlu su daha ağır olduğu için basınç daha fazla, derinlik değişmez.",
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha yoğun, şekil fark etmez.",
    "Tuzlu suda daha fazla olur çünkü daha yoğun.",
]
STILL_NOT_DEPTH = [
    "Derinlik ve hacim önemli.",
    "Geniş ve derin olan fazla.",
    "Derinlik ve taban alanı belirler.",
    "Derinlik basıncı değiştirmez.",
]


@pytest.mark.parametrize("message", DEPTH_CORRECTIONS_WITH_NEGATION)
def test_corrections_phrased_with_negation_still_advance(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is (
        SimulationState.density_transfer
    )


@pytest.mark.parametrize("message", DENSITY_WITH_COMPARED_LIQUID)
def test_density_answers_that_negate_the_other_liquid_still_finish(message: str) -> None:
    assert next_turn(SimulationState.density_transfer, message).state is (
        SimulationState.ready_to_evaluate
    )


@pytest.mark.parametrize("message", STILL_NOT_DEPTH)
def test_mentioning_the_misconception_is_not_a_contrast(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is SimulationState.depth_probe


def test_objection_to_kiko_leads_to_resolved_evidence() -> None:
    ev = evidence(
        [
            "Başlayalım!",
            "Bu yanlış Kiko, basınç derinliğe bağlı.",
            "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
        ]
    )
    assert ev.misconception_resolved
    assert ev.performance_type is PerformanceType.independent


def test_container_word_alone_is_not_treated_as_the_misconception() -> None:
    message = "Her iki kapta da derinlik aynı olduğu için basınç aynı."
    assert next_turn(SimulationState.depth_probe, message).state is (
        SimulationState.density_transfer
    )


@pytest.mark.parametrize(
    "message",
    [
        "Su miktarı basıncı değiştirmiyor, derinliğe bağlı.",
        "Basınç genişliğe göre değişmez, derinliğe göre değişir.",
        "Derinlik aynı olduğundan basınç farklı olmaz, ikisinde de eşit.",
        "Su ne kadar geniş olursa olsun basınç artmaz, derinlik artınca artar.",
    ],
)
def test_more_natural_corrections_advance(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is (
        SimulationState.density_transfer
    )


@pytest.mark.parametrize(
    "message", ["Derinlik basıncı artırmaz.", "Derinlik basıncı değiştirmiyor."]
)
def test_negating_depth_itself_never_advances(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is SimulationState.depth_probe


def test_and_linked_density_answer_finishes() -> None:
    message = "Tuzlu su tatlı sudan yoğundur ve basıncı daha fazladır."
    assert next_turn(SimulationState.density_transfer, message).state is (
        SimulationState.ready_to_evaluate
    )


@pytest.mark.parametrize(
    "message",
    [
        "Genişlik basıncı etkilemiyor, derinlik önemli.",
        "Geniş olması basıncı artırmaz, derinlik artırır.",
    ],
)
def test_contrast_verbs_in_progressive_and_causative_form(message: str) -> None:
    assert next_turn(SimulationState.depth_probe, message).state is (
        SimulationState.density_transfer
    )
