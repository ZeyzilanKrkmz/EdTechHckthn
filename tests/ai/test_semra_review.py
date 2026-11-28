"""Semra'nın iki canlı yanıtta onayladığı ret kararları."""

import pytest
from app.ai.kiko_guard import Violation, check_reply
from app.ai.kiko_prompt import ReplyIntent


@pytest.mark.parametrize(
    "reply",
    [
        "Artık seni ikna ettim! Aynı derinlikte tuzlu su olsaydı ne düşünürdün?",
        "Seni ikna edebildim! Tuzlu su olsaydı ne değişirdi?",
        "İkna oldun, ama tuzlu su olsaydı ne değişirdi?",
    ],
)
def test_kiko_cannot_claim_it_convinced_the_student(reply: str) -> None:
    assert Violation.reversed_role in check_reply(reply, ReplyIntent.concede_and_transfer)


@pytest.mark.parametrize(
    "reply",
    [
        "Bu iki tankı nasıl karşılaştırırdın? Neden öyle düşündüğünü açıkla.",
        "Nedenini anlat. Bu iki tankı nasıl karşılaştırırdın?",
        "Neden öyle düşündün? Daha fazla düşün, sonra cevapla.",
    ],
)
def test_one_question_cannot_hide_a_second_request(reply: str) -> None:
    assert Violation.extra_request in check_reply(reply, ReplyIntent.probe_depth)


def test_student_can_convince_kiko_and_answer_a_single_question() -> None:
    assert not check_reply(
        "Beni ikna ettin! Tuzlu su kullansaydık ne düşünürdün?", ReplyIntent.concede_and_transfer
    )
    assert not check_reply("Bunu bir örnekle anlatır mısın?", ReplyIntent.probe_depth)


@pytest.mark.parametrize(
    ("intent", "candidate"),
    [
        (
            ReplyIntent.concede_and_transfer,
            "Teşekkür ederim! Artık seni ikna ettim. Ama hâlâ bir şeyi anlamadım: Aynı "
            "derinlikte biri tatlı su, biri tuzlu su dolu iki tankta dipteki basınç için "
            "ne düşünüyorsun?",
        ),
        (
            ReplyIntent.defend_misconception,
            "Evet, ama basınçla suyun miktarı arasında doğrudan bir ilişki var mı? "
            "Neden öyle düşündüğünü açıkla.",
        ),
    ],
)
def test_reviewed_live_candidate_replaced_with_one_question(
    intent: ReplyIntent, candidate: str
) -> None:
    from unittest.mock import Mock

    from app.ai.config import AISettings
    from app.ai.kiko_composer import KikoReplyComposer
    from app.ai.provider import LLMProvider

    model = Mock(spec=LLMProvider)
    model.chat.return_value = candidate
    settings = AISettings.from_env({"LLM_MODEL": "fixture", "LLM_BASE_URL": "http://localhost"})
    reply = KikoReplyComposer(settings, [model]).compose(
        intent, student_message="Bir örneğim var.", transcript=[], variant_key="onay"
    )
    assert reply.fallback_used
    assert reply.source == "deterministic"
    assert reply.text != candidate
    assert reply.text.endswith("?")
    assert reply.text.count("?") == 1
    assert not check_reply(reply.text, intent)
