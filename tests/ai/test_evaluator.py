import json
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import replace

import pytest
from app.ai.config import AISettings
from app.ai.errors import AIInvalidOutputError
from app.ai.evaluator import StructuredEvidenceEvaluator
from app.ai.provider import LLMMessage
from app.dependencies import build_backend
from app.models import (
    ChatMessage,
    ChatRole,
    LearningEvidence,
    PerformanceType,
    SimulationEvaluateRequest,
    SimulationState,
    TeacherFlag,
    Topic,
)
from app.orchestration.ports import SimulationSession
from app.orchestration.services import KikoBackend

FIRST = "Geniş kapta daha çok basınç var."
DEPTH = "Derinlik aynı olduğu için basınç aynı."
DENSITY = "Tuzlu su daha yoğun, o yüzden basınç daha fazla."
KIKO = "Aynı derinlikte tuzlu su kullanırsak ne olur?"
STRICT = AISettings.from_env(
    {
        "STRICT_AI": "true",
        "LLM_MODEL": "test",
        "LLM_BASE_URL": "http://localhost",
        "EVALUATOR_LLM": "true",
    }
)
MOCK = AISettings.from_env({"MOCK_MODE": "true"})


def session() -> SimulationSession:
    return SimulationSession(
        session_id="ses_demo",
        student_id="stu_ece_8a",
        scenario_id="derin_deniz_baraj_01",
        topic=Topic.sivi_basinci,
        performance_type=PerformanceType.independent,
        state=SimulationState.ready_to_evaluate,
        transcript=[
            ChatMessage(role=role, text=text)
            for role, text in [
                (ChatRole.student, FIRST),
                (ChatRole.kiko, "Sence neden?"),
                (ChatRole.student, DEPTH),
                (ChatRole.kiko, KIKO),
                (ChatRole.student, DENSITY),
                (ChatRole.kiko, "Teşekkürler."),
            ]
        ],
    )


def output() -> dict[str, object]:
    return {
        "evidence_id": "ev_demo",
        "student_id": "stu_ece_8a",
        "scenario_id": "derin_deniz_baraj_01",
        "topic": "sivi_basinci",
        "performance_type": "independent",
        "misconception_resolved": True,
        "resolved_tag": "sivi_basinci_kap_sekline_baglidir",
        "confidence_delta": 35,
        "student_quote": DEPTH,
        "ai_reasoning": "Ece derinlik ve yoğunluk ilişkisini açıkladı.",
        "teacher_flag": "ready_for_gaz_basinci",
    }


class Provider:
    name = "primary"

    def __init__(self, raw: str) -> None:
        self.raw = raw
        self.calls = 0

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 1.0,
        max_tokens: int = 0,
    ) -> str:
        self.calls += 1
        assert json_schema == LearningEvidence.model_json_schema()
        assert temperature == 0
        assert 0 < max_tokens <= 512
        assert DEPTH not in messages[0].content
        assert messages[-1].role == "user"
        return self.raw


def test_structured_model_result_preserves_session() -> None:
    sess = session()
    before = deepcopy(sess)
    provider = Provider(json.dumps(output()))
    result = StructuredEvidenceEvaluator(STRICT, [provider]).evaluate(sess)
    assert provider.calls == 1
    assert not result.fallback_used
    assert result.evidence.model_dump(mode="json") == output()
    assert sess == before


@pytest.mark.parametrize(
    "change",
    [
        {"student_quote": "Derinlik daima belirleyicidir."},
        {"student_quote": KIKO},
        {"student_quote": FIRST},
        {"student_quote": "aynı"},
        {"student_quote": DEPTH.lower()},
        {"resolved_tag": "bilinmeyen"},
        {"resolved_tag": "gaz_basinci_sadece_yukari_etki_eder"},
        {"resolved_tag": None},
        {"student_id": "stu_other"},
        {"performance_type": "assisted"},
        {"evidence_id": "ev_foreign"},
        {"confidence_delta": 50},
        {"confidence_delta": "35"},
        {"misconception_resolved": "true"},
        {"extra_field": 1},
    ],
)
def test_invalid_model_output_never_reaches_backend_write(change: dict[str, object]) -> None:
    backend = KikoBackend(
        replace(
            build_backend().p,
            evaluator=StructuredEvidenceEvaluator(
                STRICT, [Provider(json.dumps(output() | change))]
            ),
        )
    )
    sess = session()
    backend.p.sessions.create(sess)
    twin = backend.get_twin(sess.student_id).model_copy(deep=True)
    with pytest.raises(AIInvalidOutputError):
        backend.evaluate(
            SimulationEvaluateRequest(student_id=sess.student_id, session_id=sess.session_id)
        )
    assert backend.get_twin(sess.student_id) == twin
    assert not backend.p.evidence.list_for_student(sess.student_id)


@pytest.mark.parametrize(
    "raw", ["{", json.dumps({k: v for k, v in output().items() if k != "topic"})]
)
def test_malformed_and_missing_field_rejected(raw: str) -> None:
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(STRICT, [Provider(raw)]).evaluate(session())


def test_demo_fallback_discards_invalid_payload() -> None:
    provider = Provider(json.dumps(output() | {"student_quote": "uydurma"}))
    result = StructuredEvidenceEvaluator(replace(STRICT, strict_ai=False), [provider]).evaluate(
        session()
    )
    assert result.fallback_used
    assert result.evidence.student_quote == DEPTH  # AI-06 Ş6: yanılgıyı düzelten cümle
    assert result.evidence.confidence_delta == 35


def test_unfinished_transcript_cannot_be_marked_resolved_by_model_or_fallback() -> None:
    sess = session()
    sess.transcript = sess.transcript[:2]
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(
            STRICT, [Provider(json.dumps(output() | {"student_quote": FIRST}))]
        ).evaluate(sess)
    result = StructuredEvidenceEvaluator(MOCK, []).evaluate(sess)
    assert result.evidence.confidence_delta == 0
    assert result.evidence.resolved_tag is None


def test_assisted_demo_uses_no_provider_and_keeps_independent_score() -> None:
    provider = Provider("unused")
    backend = KikoBackend(
        replace(build_backend().p, evaluator=StructuredEvidenceEvaluator(MOCK, [provider]))
    )
    sess = replace(session(), performance_type=PerformanceType.assisted)
    backend.p.sessions.create(sess)
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id=sess.student_id, session_id=sess.session_id)
    )
    assert result.fallback_used
    assert provider.calls == 0
    assert result.evidence.teacher_flag is TeacherFlag.needs_teacher_review
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 35


def test_assisted_scenario_completes_through_backend_and_never_raises_independent_score() -> None:
    """Backend'in destekli senaryosu (`derin_deniz_destekli_01`) uçtan uca değerlendirilir.

    Denetim bulgusu: evaluator yalnız `derin_deniz_baraj_01`'i kabul ediyordu; dev'deki destekli
    senaryo `ready_to_evaluate`'e ulaşıp evaluate'te "senaryo desteklenmiyor" hatası veriyordu.
    """
    from app.ai.kiko_composer import KikoReplyComposer
    from app.models import SimulationChatRequest
    from app.simulation.chat import SimulationChatService

    backend = KikoBackend(
        replace(
            build_backend().p,
            chat=SimulationChatService(KikoReplyComposer(MOCK, [])),
            evaluator=StructuredEvidenceEvaluator(MOCK, []),
        )
    )
    session_id = None
    for text in ("Başlayalım!", DEPTH, DENSITY):
        response = backend.chat(
            SimulationChatRequest(
                student_id="stu_ece_8a",
                session_id=session_id,
                scenario_id="derin_deniz_destekli_01",
                message=text,
            )
        )
        session_id = response.session_id
    assert response.performance_type is PerformanceType.assisted
    assert response.state is SimulationState.ready_to_evaluate
    assert session_id is not None
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session_id)
    )
    mastery = result.twin.topic_mastery[Topic.sivi_basinci]
    assert result.evidence.performance_type is PerformanceType.assisted
    assert result.evidence.confidence_delta == 35
    assert result.evidence.teacher_flag is TeacherFlag.needs_teacher_review
    assert mastery.independent_score == 35
    assert "sivi_basinci_kap_sekline_baglidir" in mastery.active_misconceptions


def test_unknown_scenario_is_rejected_before_model_call() -> None:
    provider = Provider("")
    sess = replace(session(), scenario_id="zirve_kampi_01")
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(STRICT, [provider]).evaluate(sess)
    assert provider.calls == 0


def test_build_evidence_evaluator_reads_env_and_works_in_mock_mode() -> None:
    from app.ai.evaluator import build_evidence_evaluator

    result = build_evidence_evaluator(MOCK).evaluate(session())
    assert result.evidence.confidence_delta == 35
    assert result.fallback_used


def test_kiko_only_transcript_rejected_before_model_call() -> None:
    provider = Provider("")
    sess = replace(session(), transcript=[ChatMessage(role=ChatRole.kiko, text=KIKO)])
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(STRICT, [provider]).evaluate(sess)
    assert provider.calls == 0


@pytest.mark.parametrize(
    "wrong", ["Yoğunluk önemli değildir.", "Tatlı su daha yoğun, basınç daha fazla."]
)
def test_transfer_must_support_direction_in_both_modes(wrong: str) -> None:
    sess = session()
    sess.transcript[-2] = ChatMessage(role=ChatRole.student, text=wrong)
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(STRICT, [Provider(json.dumps(output()))]).evaluate(sess)
    assert StructuredEvidenceEvaluator(MOCK, []).evaluate(sess).evidence.confidence_delta == 0


def test_retraction_after_transfer_requires_review() -> None:
    sess = session()
    sess.transcript.append(
        ChatMessage(role=ChatRole.student, text="Vazgeçtim, basınç kap şekline bağlıdır.")
    )
    with pytest.raises(AIInvalidOutputError):
        StructuredEvidenceEvaluator(STRICT, [Provider(json.dumps(output()))]).evaluate(sess)
    assert StructuredEvidenceEvaluator(MOCK, []).evaluate(sess).evidence.confidence_delta == 0


def test_mock_chat_and_evaluator_complete_ece_demo() -> None:
    from app.ai.kiko_composer import KikoReplyComposer
    from app.models import SimulationChatRequest
    from app.simulation.chat import SimulationChatService

    backend = KikoBackend(
        replace(
            build_backend().p,
            chat=SimulationChatService(KikoReplyComposer(MOCK, [])),
            evaluator=StructuredEvidenceEvaluator(MOCK, []),
        )
    )
    session_id = None
    for text in ("Başlayalım!", DEPTH, DENSITY):
        response = backend.chat(
            SimulationChatRequest(
                student_id="stu_ece_8a",
                session_id=session_id,
                scenario_id="derin_deniz_baraj_01",
                performance_type=PerformanceType.independent,
                message=text,
            )
        )
        session_id = response.session_id
    assert session_id is not None
    result = backend.evaluate(
        SimulationEvaluateRequest(student_id="stu_ece_8a", session_id=session_id)
    )
    assert result.twin.topic_mastery[Topic.sivi_basinci].independent_score == 70
    assert result.evidence.student_quote == DEPTH  # AI-06 Ş6: yanılgıyı düzelten cümle
    assert result.fallback_used
