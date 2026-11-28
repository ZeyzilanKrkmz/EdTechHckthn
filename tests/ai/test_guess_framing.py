"""SEMRA-AI-07 (UX analizi H2, karar K-018): Kiko'nun yanılgısı "tahmin" olarak sunulur.

Canlı model "Doğru cevap ne?" sorusuna "İkinci tankın dibindeki basınç daha fazladır." dedi;
öğrenci rol gereği savunulan yanlış fikri ders bilgisi gibi okuyabilir.
"""

import pytest
from app.ai.config import AISettings
from app.ai.kiko_composer import KikoReplyComposer
from app.ai.kiko_guard import Violation, check_reply
from app.ai.kiko_prompt import SCRIPTED_INTENTS, ReplyIntent
from app.ai.kiko_replies import DETERMINISTIC_REPLIES
from app.models import SimulationState
from app.simulation.state_machine import next_turn

ANSWER_REQUESTS = [
    "Doğru cevap ne?",
    "Cevabı söyler misin?",
    "Lütfen sen söyle, hangisinde basınç fazla?",
    "Bilmiyorum, sen söyle.",
    "Cevabı ver artık.",
    "dogru cevap ne",
    "Sen söylesene.",
    "Söylesene cevabı!",
]


def test_opening_presents_the_misconception_as_a_guess() -> None:
    (opening,) = DETERMINISTIC_REPLIES[ReplyIntent.opening_misconception]
    assert "tahmin" in opening
    assert "emin değilim" in opening
    assert check_reply(opening, ReplyIntent.opening_misconception) == []


@pytest.mark.parametrize("message", ANSWER_REQUESTS)
@pytest.mark.parametrize(
    ("state", "intent"),
    [
        (SimulationState.depth_probe, ReplyIntent.answer_request),
        (SimulationState.density_transfer, ReplyIntent.answer_request_transfer),
    ],
)
def test_answer_requests_get_their_own_intent_and_keep_the_stage(
    state: SimulationState, intent: ReplyIntent, message: str
) -> None:
    turn = next_turn(state, message)
    assert turn.intent is intent
    assert turn.state is state


@pytest.mark.parametrize(
    ("state", "message"),
    [
        (SimulationState.depth_probe, "Doğru cevap derinlik."),
        (SimulationState.depth_probe, "Bence doğru cevap derinlik."),
        (SimulationState.depth_probe, "Sence doğru cevap derinlik mi?"),
        (SimulationState.depth_probe, "İkisinde de basınç aynı, doğru cevap bu."),
        (SimulationState.depth_probe, "Senin cevabın neden yanlış, çünkü derinlik aynı."),
        (SimulationState.depth_probe, "Neden öyle düşündüğünü söyler misin?"),
        (SimulationState.density_transfer, "Doğru cevap: tuzlu suda daha fazla olur."),
        (SimulationState.density_transfer, "Tuzlu suda daha fazla olur, doğru cevap bu."),
    ],
)
def test_own_answers_and_counter_questions_are_not_answer_requests(
    state: SimulationState, message: str
) -> None:
    assert next_turn(state, message).intent not in (
        ReplyIntent.answer_request,
        ReplyIntent.answer_request_transfer,
    )


def test_transfer_stage_reply_does_not_reopen_the_misconception() -> None:
    for reply in DETERMINISTIC_REPLIES[ReplyIntent.answer_request_transfer]:
        assert "tahminim" not in reply
        assert "tuzlu" in reply.lower()
        assert check_reply(reply, ReplyIntent.answer_request_transfer) == []


def test_consecutive_answer_requests_get_different_replies() -> None:
    from app.models import ChatMessage, ChatRole

    composer = KikoReplyComposer(AISettings.from_env({"MOCK_MODE": "true"}), [])
    transcript: list[ChatMessage] = []
    previous = None
    for turn in range(6):
        reply = composer.compose(
            ReplyIntent.answer_request,
            transcript=transcript,
            student_message="Doğru cevap ne?",
            variant_key=f"ses_x:{turn}",
        ).text
        assert reply != previous
        transcript += [
            ChatMessage(role=ChatRole.student, text="Doğru cevap ne?"),
            ChatMessage(role=ChatRole.kiko, text=reply),
        ]
        previous = reply


def test_answer_request_reply_is_scripted_and_never_reaches_the_model() -> None:
    assert ReplyIntent.answer_request in SCRIPTED_INTENTS

    class Exploding:
        name = "primary"

        def chat(self, *args: object, **kwargs: object) -> str:
            raise AssertionError("model çağrılmamalı")

    settings = AISettings.from_env({"LLM_MODEL": "test", "LLM_BASE_URL": "http://localhost"})
    reply = KikoReplyComposer(settings, [Exploding()]).compose(
        ReplyIntent.answer_request,
        transcript=[],
        student_message="Doğru cevap ne?",
        variant_key="k",
    )
    assert not reply.fallback_used
    assert reply.source == "scripted"
    assert "emin değilim" in reply.text or "bilmiyorum" in reply.text.lower()


def test_explanation_wins_over_an_answer_request_word() -> None:
    message = "Sen söyle demeyeceğim: derinlik aynı olduğu için basınç aynı."
    assert next_turn(SimulationState.depth_probe, message).state is (
        SimulationState.density_transfer
    )


@pytest.mark.parametrize(
    "reply",
    [
        "İkinci tankın dibindeki basınç daha fazladır. Bu durumda neyi göz önünde bulundurdun?",
        "Geniş tankın dibindeki basınç daha fazladır. Sen neden farklı düşünüyorsun?",
        "Geniş tankta basınç daha yüksek olur. Sence neden?",
    ],
)
@pytest.mark.parametrize("intent", [ReplyIntent.defend_misconception, ReplyIntent.probe_depth])
def test_confident_pressure_claim_without_hedge_is_rejected(
    reply: str, intent: ReplyIntent
) -> None:
    assert Violation.unhedged_claim in check_reply(reply, intent)


@pytest.mark.parametrize(
    "reply",
    [
        "Bence geniş tankın dibindeki basınç daha fazla, çünkü daha çok su var. Sen neden farklı "
        "düşünüyorsun?",
        "Benim tahminim geniş tankta basınç daha fazla. Sence neden yanılıyor olabilirim?",
        "Hmm, yine de geniş tankta tonlarca fazladan su var. O kadar suyun ağırlığı dibe hiç "
        "yansımıyor mu sence?",
    ],
)
def test_hedged_or_claimless_defence_passes(reply: str) -> None:
    assert Violation.unhedged_claim not in check_reply(reply, ReplyIntent.defend_misconception)


def test_answer_request_is_not_counted_as_a_hint() -> None:
    """Yoğunluk aşamasında "Doğru cevap ne?" eskiden hint_density alıyordu (ipucu sayılırdı)."""
    from dataclasses import replace

    from app.ai.evaluator import StructuredEvidenceEvaluator, _grounding
    from app.dependencies import build_backend
    from app.models import PerformanceType, SimulationChatRequest
    from app.orchestration.services import KikoBackend
    from app.simulation.chat import SimulationChatService

    mock = AISettings.from_env({"MOCK_MODE": "true", "EVIDENCE_HINT_DOWNGRADE": "true"})
    backend = KikoBackend(
        replace(
            build_backend().p,
            chat=SimulationChatService(KikoReplyComposer(mock, [])),
            evaluator=StructuredEvidenceEvaluator(mock, []),
        )
    )
    session_id = None
    for text in (
        "Başlayalım!",
        "Derinlik aynı olduğu için basınç aynı.",
        "Doğru cevap ne?",
        "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    ):
        session_id = backend.chat(
            SimulationChatRequest(
                student_id="stu_ece_8a",
                session_id=session_id,
                scenario_id="derin_deniz_baraj_01",
                message=text,
            )
        ).session_id
    assert session_id is not None
    session = backend.p.sessions.get(session_id)
    assert session is not None
    grounding = _grounding(session)
    assert grounding.density_hints == 0
    assert grounding.probes == 0
    ev = StructuredEvidenceEvaluator(mock, []).evaluate(session).evidence
    assert ev.misconception_resolved
    assert ev.performance_type is PerformanceType.independent


@pytest.mark.parametrize(
    "reply",
    [
        "Bence öyle. Geniş tankta basınç daha fazla. Sen neden farklı düşünüyorsun?",
        "Bana kalırsa geniş tankta basınç daha fazla. Sen ne dersin?",
        "Basıncı düşünmek azıcık zor ama geniş tank bana ilginç geliyor. Sen ne düşünüyorsun?",
    ],
)
def test_hedge_anywhere_and_harmless_words_pass(reply: str) -> None:
    assert Violation.unhedged_claim not in check_reply(reply, ReplyIntent.defend_misconception)


def test_pushing_harder_claim_without_hedge_is_rejected() -> None:
    reply = "Geniş tanktaki su dibe daha çok bastırır. Sen neden farklı düşünüyorsun?"
    assert Violation.unhedged_claim in check_reply(reply, ReplyIntent.defend_misconception)
