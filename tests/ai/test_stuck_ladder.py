"""SEMRA-AI-08 (UX analizi H6, karar K-019): takılan öğrenciye basamak.

Canlı/çevrimdışı S5: 8 kez "Bilmiyorum." yazan öğrenciye Kiko aynı cümleyi 8 turun 5'inde
tekrarladı, diğer turlarda daha zor istekler geldi. Karar: 3. takılışta kolay ipucu, 5.
takılıştan itibaren Kiko kuralı anlatır ve iki tanka uygulamayı öğrenciye bırakır. Basamaklar
ipucu sayılır; öğretmene devir yok.
"""

from dataclasses import replace
from itertools import pairwise

import pytest
from app.ai.config import AISettings
from app.ai.evaluator import StructuredEvidenceEvaluator, _grounding, copies_kiko
from app.ai.kiko_composer import KikoReplyComposer
from app.ai.kiko_guard import Violation, check_reply
from app.ai.kiko_prompt import SCRIPTED_INTENTS, ReplyIntent
from app.ai.kiko_replies import DETERMINISTIC_REPLIES
from app.dependencies import build_backend
from app.models import PerformanceType, SimulationChatRequest, SimulationState
from app.orchestration.services import KikoBackend
from app.simulation.chat import SimulationChatService
from app.simulation.state_machine import (
    EASY_HINT_AT,
    TEACH_AT,
    next_turn,
    replay,
    stuck_turns,
)

DEPTH = SimulationState.depth_probe
DENSITY = SimulationState.density_transfer
DEPTH_OK = "Derinlik aynı olduğu için basınç aynı."
DENSITY_OK = "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek."
LADDER = (
    ReplyIntent.easy_hint_depth,
    ReplyIntent.easy_hint_density,
    ReplyIntent.teach_depth,
    ReplyIntent.teach_density,
)


def _backend(**env: str) -> KikoBackend:
    mock = AISettings.from_env({"MOCK_MODE": "true", **env})
    return KikoBackend(
        replace(
            build_backend().p,
            chat=SimulationChatService(KikoReplyComposer(mock, [])),
            evaluator=StructuredEvidenceEvaluator(mock, []),
        )
    )


def _talk(backend: KikoBackend, messages: list[str]) -> tuple[str, list[str]]:
    session_id: str | None = None
    replies: list[str] = []
    for text in messages:
        response = backend.chat(
            SimulationChatRequest(
                student_id="stu_ece_8a",
                session_id=session_id,
                scenario_id="derin_deniz_baraj_01",
                message=text,
            )
        )
        session_id = response.session_id
        replies.append(response.reply.text)
    assert session_id is not None
    return session_id, replies


@pytest.mark.parametrize(
    ("state", "message", "normal", "easy", "teach"),
    [
        (
            DEPTH,
            "Bilmiyorum.",
            ReplyIntent.defend_misconception,
            ReplyIntent.easy_hint_depth,
            ReplyIntent.teach_depth,
        ),
        (
            DENSITY,
            "Bilmiyorum.",
            ReplyIntent.hint_density,
            ReplyIntent.easy_hint_density,
            ReplyIntent.teach_density,
        ),
        (
            DEPTH,
            "Doğru cevap ne?",
            ReplyIntent.answer_request,
            ReplyIntent.easy_hint_depth,
            ReplyIntent.teach_depth,
        ),
        (
            DENSITY,
            "Cevap ne?",
            ReplyIntent.answer_request_transfer,
            ReplyIntent.easy_hint_density,
            ReplyIntent.teach_density,
        ),
    ],
)
def test_ladder_escalates_on_the_third_and_fifth_stuck_turn(
    state: SimulationState,
    message: str,
    normal: ReplyIntent,
    easy: ReplyIntent,
    teach: ReplyIntent,
) -> None:
    intents = [next_turn(state, message, stuck).intent for stuck in range(7)]
    assert (EASY_HINT_AT, TEACH_AT) == (3, 5)
    assert intents == [normal, normal, easy, easy, teach, teach, teach]
    assert all(next_turn(state, message, stuck).state is state for stuck in range(7))


@pytest.mark.parametrize("stuck", [0, 2, 4, 10])
def test_a_correct_answer_always_advances_whatever_the_stuck_count(stuck: int) -> None:
    assert next_turn(DEPTH, DEPTH_OK, stuck).intent is ReplyIntent.concede_and_transfer
    assert next_turn(DENSITY, DENSITY_OK, stuck).intent is ReplyIntent.wrap_up


@pytest.mark.parametrize(
    ("state", "message", "intent"),
    [
        (DEPTH, "Belki derinlikle ilgilidir.", ReplyIntent.probe_depth),
        (DENSITY, "Bence tuzlu suda daha fazla olur.", ReplyIntent.ask_density_reason),
    ],
)
def test_on_track_answers_keep_their_question_but_count_as_stuck(
    state: SimulationState, message: str, intent: ReplyIntent
) -> None:
    assert next_turn(state, message, 6).intent is intent
    to_stage = ["Başla"] + ([DEPTH_OK] if state is DENSITY else [])
    assert stuck_turns([*to_stage, message, message, message, message], state) == 4
    teach = ReplyIntent.teach_depth if state is DEPTH else ReplyIntent.teach_density
    assert next_turn(state, "Bilmiyorum.", 4).intent is teach


def test_stuck_count_resets_when_the_stage_changes() -> None:
    messages = ["Başla", "Bilmiyorum.", "Bilmiyorum.", "Bilmiyorum.", "Bilmiyorum.", DEPTH_OK]
    assert stuck_turns(messages, DENSITY) == 0
    steps = list(replay([*messages, "Bilmiyorum."]))
    assert [s.stuck_after for s in steps] == [0, 1, 2, 3, 4, 0, 1]
    assert steps[-1].turn.intent is ReplyIntent.hint_density


def test_stuck_count_is_zero_when_replay_disagrees_with_the_stored_stage() -> None:
    messages = ["Başla", "Bilmiyorum.", "Bilmiyorum.", "Bilmiyorum."]
    assert stuck_turns(messages, DEPTH) == 3
    assert stuck_turns(messages, DENSITY) == 0
    assert stuck_turns([], DEPTH) == 0


def test_same_wrong_answer_three_times_gives_three_different_kiko_sentences() -> None:
    """UX H6 kabul ölçütü."""
    _, replies = _talk(_backend(), ["Başla", "Bilmiyorum.", "Bilmiyorum.", "Bilmiyorum."])
    stuck_replies = replies[1:]
    assert len(set(stuck_replies)) == 3
    assert stuck_replies[2] == DETERMINISTIC_REPLIES[ReplyIntent.easy_hint_depth][0]


def test_s5_student_is_taught_then_can_finish_with_an_assisted_record() -> None:
    backend = _backend(EVIDENCE_HINT_DOWNGRADE="true")
    session_id, replies = _talk(backend, ["Başla", *["Bilmiyorum."] * 8, DEPTH_OK, DENSITY_OK])
    stuck_replies = replies[1:9]
    assert all(a != b for a, b in pairwise(stuck_replies))
    easy = DETERMINISTIC_REPLIES[ReplyIntent.easy_hint_depth]
    teach = DETERMINISTIC_REPLIES[ReplyIntent.teach_depth]
    # Sıralı basamak: önce 5 metre ipucu, önce "tahminim yanlışmış" anlatımı.
    assert stuck_replies[2:6] == [easy[0], easy[1], teach[0], teach[1]]
    assert "tahminim yanlışmış" in teach[0]
    session = backend.p.sessions.get(session_id)
    assert session is not None
    assert session.state is SimulationState.ready_to_evaluate
    grounding = _grounding(session)
    assert grounding.easy_hints == 2
    assert grounding.lessons == 4
    assert grounding.hinted
    ev = (
        StructuredEvidenceEvaluator(
            AISettings.from_env({"MOCK_MODE": "true", "EVIDENCE_HINT_DOWNGRADE": "true"}), []
        )
        .evaluate(session)
        .evidence
    )
    assert ev.misconception_resolved
    assert ev.performance_type is PerformanceType.assisted
    assert "2 kolay ipucundan" in ev.ai_reasoning
    assert "kuralı 4 kez anlatmasından" in ev.ai_reasoning


def test_unresolved_stuck_session_tells_the_teacher_what_kiko_did() -> None:
    backend = _backend()
    session_id, _ = _talk(backend, ["Başla", *["Bilmiyorum."] * 5])
    session = backend.p.sessions.get(session_id)
    assert session is not None
    ev = (
        StructuredEvidenceEvaluator(AISettings.from_env({"MOCK_MODE": "true"}), [])
        .evaluate(session)
        .evidence
    )
    assert not ev.misconception_resolved
    assert "Takıldığı için Kiko 2 kolay ipucu verdi, kuralı 1 kez anlattı." in ev.ai_reasoning


@pytest.mark.parametrize("intent", LADDER)
def test_ladder_replies_are_scripted_valid_and_leave_the_conclusion_to_the_student(
    intent: ReplyIntent,
) -> None:
    assert intent in SCRIPTED_INTENTS
    for reply in DETERMINISTIC_REPLIES[intent]:
        assert check_reply(reply, intent) == []
        low = reply.lower()
        assert "aynı basınç" not in low
        assert "basınç aynı" not in low
        assert "?" in reply


def test_easy_depth_hint_never_states_the_depth_rule() -> None:
    for reply in DETERMINISTIC_REPLIES[ReplyIntent.easy_hint_depth]:
        assert Violation.direct_answer not in check_reply(reply, ReplyIntent.probe_depth)


@pytest.mark.parametrize(
    ("reply", "intent"),
    [
        ("Bence iki tankta da basınç aynı. Sen ne dersin?", ReplyIntent.teach_depth),
        ("İki tankta eşit basınç var. Neden sence?", ReplyIntent.easy_hint_depth),
        ("Basınç tuzlu suda daha yüksek. Neden?", ReplyIntent.easy_hint_density),
        ("Tuzlu su tankının dibinde daha çok basınç olur. Neden?", ReplyIntent.teach_density),
        ("Basınç derinliğe bağlıdır. Ne dersin?", ReplyIntent.easy_hint_depth),
    ],
)
def test_guard_rejects_ladder_text_that_gives_away_the_tank_conclusion(
    reply: str, intent: ReplyIntent
) -> None:
    assert Violation.direct_answer in check_reply(reply, intent)


def test_ladder_reply_never_reaches_the_model() -> None:
    class Exploding:
        name = "primary"

        def chat(self, *args: object, **kwargs: object) -> str:
            raise AssertionError("model çağrılmamalı")

    settings = AISettings.from_env({"LLM_MODEL": "test", "LLM_BASE_URL": "http://localhost"})
    composer = KikoReplyComposer(settings, [Exploding()])
    for intent in LADDER:
        reply = composer.compose(
            intent, transcript=[], student_message="Bilmiyorum.", variant_key="k"
        )
        assert reply.source == "scripted"
        assert not reply.fallback_used


@pytest.mark.parametrize(
    "answer",
    [
        "Daha fazla basınç olur.",
        "Dibinde basınç daha fazla olur.",
        "Tuzlu suda basınç artar.",
        "Tuzlu su tankında daha fazla",
    ],
)
def test_applying_the_density_lesson_is_asked_why_not_taught_again(answer: str) -> None:
    """AI-08 denetimi: anlatımdan sonra doğru uygulama yine anlatım alıyordu (Kiko döngüsü)."""
    assert next_turn(DENSITY, answer, TEACH_AT).intent is ReplyIntent.ask_density_reason


@pytest.mark.parametrize(
    "answer",
    [
        "Basınç daha az olur.",
        "Tatlı suda daha fazla basınç olur.",
        "Basınç artmaz.",
        "Daha fazla olur.",
        # 2. tur denetimi: yanılgı ve konu dışı cümleler doğru yönde tahmin sayılıyordu.
        "Geniş tankta basınç daha fazla olur.",
        "Su miktarı fazla olunca basınç daha fazla olur.",
        "Kap şekli önemli, basınç daha fazla olur.",
        "Derin tankta basınç daha fazla olur.",
        "İkisinde de basınç daha fazla olur.",
        "Hava basıncı daha fazla olur.",
        "Tuzlu su tankı daha büyük.",
        "Tuzlu su tankı daha yüksek.",
        "Tuzlu su tankında daha çok tuz var.",
    ],
)
def test_wrong_or_vague_density_answers_still_get_the_ladder(answer: str) -> None:
    assert next_turn(DENSITY, answer, TEACH_AT).intent is ReplyIntent.teach_density


def test_lesson_questions_ask_for_the_reason_too() -> None:
    """AI-08 denetimi: "İki tankta da basınç aynı." tek başına ilerlemez; soru gerekçeyi ister."""
    for intent in (ReplyIntent.teach_depth, ReplyIntent.teach_density):
        for reply in DETERMINISTIC_REPLIES[intent]:
            assert reply.endswith("neden?")
    assert "tahminim yanlışmış" in DETERMINISTIC_REPLIES[ReplyIntent.teach_depth][0].lower()


@pytest.mark.parametrize(
    ("reply", "intent"),
    [
        ("İki tankın dibindeki basınç da aynıdır. Sence neden?", ReplyIntent.teach_depth),
        ("Basınçlar eşittir. Neden?", ReplyIntent.teach_depth),
        ("İkisinde de basınç değişmez. Neden?", ReplyIntent.easy_hint_depth),
        ("Tuzlu suda basınç artar. Neden?", ReplyIntent.teach_density),
    ],
)
def test_guard_rejects_suffixed_and_verbal_tank_conclusions(
    reply: str, intent: ReplyIntent
) -> None:
    assert Violation.direct_answer in check_reply(reply, intent)


def test_copying_kikos_lesson_is_not_counted_as_the_students_correction() -> None:
    """AI-08 denetimi: Kiko'nun cümlesini yapıştıran öğrenci bağımsız +35 alıyordu."""
    teach_depth = DETERMINISTIC_REPLIES[ReplyIntent.teach_depth][0]
    teach_density = DETERMINISTIC_REPLIES[ReplyIntent.teach_density][0]
    copied_depth = (
        "sıvının dibindeki basınç kabın genişliğine değil, suyun ne kadar derin olduğuna bağlıymış"
    )
    copied_density = "aynı derinlikte, yoğunluğu fazla olan sıvı dibe daha çok basınç yapar"
    assert copied_depth in teach_depth
    assert copied_density in teach_density
    backend = _backend()
    session_id, _ = _talk(
        backend, ["Başla", *["Bilmiyorum."] * 5, copied_depth, *["Bilmiyorum."] * 5, copied_density]
    )
    session = backend.p.sessions.get(session_id)
    assert session is not None
    grounding = _grounding(session)
    assert grounding.copies == 2
    assert not grounding.ready
    ev = (
        StructuredEvidenceEvaluator(AISettings.from_env({"MOCK_MODE": "true"}), [])
        .evaluate(session)
        .evidence
    )
    assert not ev.misconception_resolved
    assert ev.confidence_delta == 0
    assert "Kiko'nun cümlesinin tekrarıydı" in ev.ai_reasoning


@pytest.mark.parametrize(
    ("student", "copied"),
    [
        ("Sıvının dibindeki basınç kabın genişliğine değil, derinliğe bağlıymış.", True),
        ("Derinlik aynı olduğu için iki tankta basınç aynı.", False),
        ("Basınç suyun ne kadar derin olduğuna bağlı, iki tankta da aynı olur.", False),
        ("Bilmiyorum.", False),
    ],
)
def test_copy_detection_separates_pasting_from_applying(student: str, copied: bool) -> None:
    lesson = DETERMINISTIC_REPLIES[ReplyIntent.teach_depth]
    assert copies_kiko(student, lesson) is copied


@pytest.mark.parametrize(
    "student",
    [
        "Bence de Kiko haklı, sıvının dibindeki basınç kabın genişliğine değil, suyun ne kadar "
        "derin olduğuna bağlı.",
        "Sıvının dibindeki basınç bence kabın genişliğine değil, suyun ne kadar derin olduğuna "
        "bağlı.",
        "Kiko dediği gibi aynı derinlikte yoğunluğu fazla olan sıvı dibe daha çok basınç yapar, "
        "bu yüzden tuzlu su tankında basınç daha fazla.",
    ],
)
def test_padded_or_lightly_edited_copy_is_still_a_copy(student: str) -> None:
    """2. tur denetimi: başa kelime eklemek ya da tek kelime değiştirmek kopyayı gizliyordu."""
    lessons = (
        DETERMINISTIC_REPLIES[ReplyIntent.teach_depth]
        + DETERMINISTIC_REPLIES[ReplyIntent.teach_density]
    )
    assert copies_kiko(student, lessons)


def test_own_words_after_a_lesson_are_not_a_copy() -> None:
    lessons = (
        DETERMINISTIC_REPLIES[ReplyIntent.teach_depth]
        + DETERMINISTIC_REPLIES[ReplyIntent.teach_density]
    )
    for student in (
        "Derinlik aynı olduğu için iki tankta basınç aynı.",
        "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
        "İki tankta da su 5 metre, o yüzden basınç eşit.",
    ):
        assert not copies_kiko(student, lessons)


def test_ladder_through_api_with_default_settings_keeps_independent_score(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Uçtan uca, gerçek backend + varsayılan ayar (K-013 açık): basamakla çözen öğrenci
    destekli kaydedilir, bağımsız skor 35 kalır, öğretmen kartında boş sonraki adım yok."""
    from dataclasses import replace

    from app.ai.config import AISettings
    from app.ai.evaluator import build_evidence_evaluator
    from app.dependencies import build_backend
    from app.main import create_app
    from app.orchestration.services import KikoBackend
    from app.simulation.chat import build_chat_service
    from fastapi.testclient import TestClient

    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = AISettings.from_env({"MOCK_MODE": "true"})
    assert settings.evidence_hint_downgrade is True
    base = build_backend()
    backend = KikoBackend(
        replace(
            base.p,
            chat=build_chat_service(settings),
            evaluator=build_evidence_evaluator(settings),
        )
    )
    client = TestClient(create_app(backend))
    ece = "stu_ece_8a"
    client.post("/api/demo/reset", json={"student_id": ece})
    stuck = "Bilmiyorum."
    messages = [
        "Başlayalım!",
        *[stuck] * 5,
        "Derinlik aynı olduğu için basınç aynı.",
        *[stuck] * 5,
        "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    ]
    session_id = None
    for message in messages:
        body = {"student_id": ece, "scenario_id": "derin_deniz_baraj_01", "message": message}
        if session_id:
            body["session_id"] = session_id
        response = client.post("/api/simulation/chat", json=body)
        assert response.status_code == 200, response.text
        session_id = response.json()["session_id"]
    assert response.json()["state"] == "ready_to_evaluate"
    evidence = client.post(
        "/api/simulation/evaluate", json={"student_id": ece, "session_id": session_id}
    ).json()["evidence"]
    assert evidence["performance_type"] == "assisted"
    assert evidence["teacher_flag"] == "needs_teacher_review"
    step = evidence["ai_reasoning"].split("Sonraki adım:")[1]
    assert not step.lstrip().startswith(";")
    assert "derinlik karşılaştırmasını" in step
    assert "yoğunluk karşılaştırmasını" in step
    twin = client.get(f"/api/twin/{ece}").json()
    assert twin["topic_mastery"]["sivi_basinci"]["independent_score"] == 35


@pytest.mark.parametrize(
    "student",
    [
        # 3. tur denetimi: soruyu cevabın içinde tekrar eden bağımsız öğrenci kopya sayılıyordu.
        "Tanklardan birini aynı yüksekliğe kadar tuzlu suyla doldursak dipteki basınç artar "
        "çünkü tuzlu su daha yoğun.",
        "Aynı derinlikte biri tatlı su biri tuzlu su dolu iki tank varsa tuzlu olanda basınç "
        "fazla çünkü tuzlu su yoğun.",
        # Kolay ipucunun olgusunu sonuca bağlamak uygulamadır (destekli), kopya değil.
        "Yumurta tuzlu suda yüzer çünkü tuzlu su daha yoğundur, bu yüzden dipteki basınç daha "
        "fazla.",
    ],
)
def test_echoing_kikos_question_or_hint_fact_is_not_a_copy(student: str) -> None:
    every_kiko_text = [text for texts in DETERMINISTIC_REPLIES.values() for text in texts]
    assert not copies_kiko(student, every_kiko_text)


def test_independent_student_who_echoes_the_transfer_question_is_resolved() -> None:
    concede = DETERMINISTIC_REPLIES[ReplyIntent.concede_and_transfer][0]
    assert "aynı derinlikte biri tatlı su, biri tuzlu su" in concede
    backend = _backend()
    session_id, _ = _talk(
        backend,
        [
            "Başla",
            DEPTH_OK,
            "Aynı derinlikte biri tatlı su biri tuzlu su dolu iki tank varsa tuzlu olanda basınç "
            "fazla çünkü tuzlu su yoğun.",
        ],
    )
    session = backend.p.sessions.get(session_id)
    assert session is not None
    grounding = _grounding(session)
    assert grounding.copies == 0
    assert grounding.ready


@pytest.mark.parametrize(
    ("answer", "intent"),
    [
        # 3. tur denetimi: kısa tahminler "neden?" alır. Karar A: öznesiz tahmin + gerekçe tek
        # mesajda kapanış vermez (kurallar yanlış gerekçeyi ayıramıyor); tam cümle gerekir.
        ("Daha yoğun olduğu için basınç daha fazla olur.", ReplyIntent.ask_full_density),
        ("Dibinde basınç daha fazla olur çünkü daha yoğun.", ReplyIntent.ask_full_density),
        ("Daha fazla olur çünkü daha yoğun.", ReplyIntent.ask_full_density),
        ("Dipteki basınç daha fazla olur.", ReplyIntent.ask_density_reason),
        ("Dipteki basınç artar.", ReplyIntent.ask_density_reason),
        ("Bence basınç daha fazla olur.", ReplyIntent.ask_density_reason),
        ("Tuzlu olanda daha fazla.", ReplyIntent.ask_density_reason),
    ],
)
def test_answers_to_the_density_lesson_question_move_on(answer: str, intent: ReplyIntent) -> None:
    assert next_turn(DENSITY, answer, TEACH_AT).intent is intent


@pytest.mark.parametrize(
    "answer",
    [
        "Geniş tank daha ağır olduğu için basınç daha fazla olur.",
        "Tatlı su daha yoğun olduğu için basınç daha fazla.",
        "Çok su olduğu için basınç daha fazla olur.",
        "Basınç daha fazla olur çünkü daha çok su var.",
        "Daha az yoğun olduğu için basınç daha fazla.",
        "Daha fazla olur çünkü geniş.",
        "Geniş tankta basınç daha fazla olur çünkü daha ağır.",
        "Hava basıncı daha fazla olur çünkü daha yoğun.",
    ],
)
def test_claim_with_a_flawed_reason_still_gets_the_lesson(answer: str) -> None:
    assert next_turn(DENSITY, answer, TEACH_AT).intent is ReplyIntent.teach_density


def test_correct_answers_after_the_density_lesson_never_get_the_lesson_again() -> None:
    """5. tur denetimi: Kiko'nun her sorusuna doğru cevap veren öğrenci dersi iki kez daha
    dinliyordu. Karar A korunur: gerekçe görevi bitirmez, Kiko tek cümle ister."""
    teach = DETERMINISTIC_REPLIES[ReplyIntent.teach_density]
    _, replies = _talk(
        _backend(),
        [
            "Başla",
            DEPTH_OK,
            *["Bilmiyorum."] * 5,
            "Basınç daha fazla olur.",
            "Çünkü tuzlu su daha yoğun.",
            "Daha yoğun olduğu için basınç daha fazla olur.",
            "Tuzlu su daha yoğun olduğu için basınç daha fazla.",
        ],
    )
    after_lesson = replies[-4:-1]
    assert replies[6] in teach
    assert not any(reply in teach for reply in after_lesson)
    assert after_lesson[1] in DETERMINISTIC_REPLIES[ReplyIntent.ask_full_density]


@pytest.mark.parametrize(
    ("answer", "intent"),
    [
        ("Çünkü aynı hacimde tuzlu su daha ağır.", ReplyIntent.ask_full_density),
        ("Çünkü tuzlu su tatlı sudan daha yoğun.", ReplyIntent.ask_full_density),
        ("Çünkü tatlı su tuzlu sudan daha yoğun.", ReplyIntent.teach_density),
        ("Çünkü geniş tankın suyu daha ağır.", ReplyIntent.teach_density),
        ("Çünkü hacmi daha büyük ve ağır.", ReplyIntent.teach_density),
        ("Çünkü yağ gibi yoğun.", ReplyIntent.teach_density),
        ("Çünkü yoğunluğu çok düşük.", ReplyIntent.teach_density),
        ("Çünkü kabı daha ağır.", ReplyIntent.teach_density),
    ],
)
def test_only_sound_density_reasons_skip_the_lesson(answer: str, intent: ReplyIntent) -> None:
    assert next_turn(DENSITY, answer, TEACH_AT).intent is intent


def test_one_sentence_request_counts_as_density_support() -> None:
    backend = _backend()
    session_id, _ = _talk(
        backend,
        ["Başla", DEPTH_OK, "Çünkü daha yoğun.", DENSITY_OK],
    )
    session = backend.p.sessions.get(session_id)
    assert session is not None
    grounding = _grounding(session)
    assert grounding.sentence_requests == 1
    assert grounding.density_hints == 0  # ipucu sorusu değil, ayrı olgu (6. tur)
    assert grounding.hinted


AUDIT23_WRONG_BELIEFS = [
    "Tuzlu su daha yoğun ama basınç aynı kalır.",
    "Tuzlu su daha yoğun ama basınç değişmez.",
    "Tuzlu su daha yoğun ama basınç eşit olur.",
    "Tuzlu su daha yoğun, ikisinde de basınç aynı.",
    "Daha yoğun ama basınç farklı olmaz.",
    "Tuz yoğunlaşır ve dibe çöker, basınç aynı kalır.",
    "Çünkü daha ağır olan tatlı su.",
    "Çünkü daha yoğun olan tatlı su.",
    "Çünkü tatlı su da tuzlu su da yoğun.",
    "Tuzlu su daha yoğun ama derinlik önemsiz.",
    "Tuzlu su daha yoğun, aslında hayır.",
    "Çünkü daha yoğun ama aslında basınç aynı.",
    "Yoğunluk farkı önemsiz.",
]


@pytest.mark.parametrize("stuck", [0, TEACH_AT])
@pytest.mark.parametrize("answer", AUDIT23_WRONG_BELIEFS)
def test_complete_but_wrong_belief_gets_correction_not_a_one_sentence_request(
    answer: str, stuck: int
) -> None:
    """6. tur denetimi: yanlış inanç "tek cümle yaz" alıp düzeltilmiyordu."""
    intent = next_turn(DENSITY, answer, stuck).intent
    assert intent in (
        ReplyIntent.hint_density,
        ReplyIntent.easy_hint_density,
        ReplyIntent.teach_density,
    )


@pytest.mark.parametrize(
    "answer", ["Çünkü daha yoğun.", "Tuzlu su daha yoğun ama basınç aynı kalır."]
)
def test_repeating_the_same_reason_still_climbs_the_ladder(answer: str) -> None:
    """6. tur denetimi: aynı yarım gerekçe sonsuz "tek cümle yaz" döngüsü yapıyordu."""
    intents = [step.turn.intent for step in replay(["Başla", DEPTH_OK, *[answer] * 8])][2:]
    assert ReplyIntent.teach_density in intents[: TEACH_AT + 1]
    streak = 0
    for intent in intents:
        streak = streak + 1 if intent is ReplyIntent.ask_full_density else 0
        assert streak <= 2


def test_second_one_sentence_request_offers_a_sentence_frame() -> None:
    first, frame = DETERMINISTIC_REPLIES[ReplyIntent.ask_full_density]
    _, replies = _talk(
        _backend(), ["Başla", DEPTH_OK, "Çünkü daha yoğun.", "Daha ağır olduğu için."]
    )
    assert replies[-2:] == [first, frame]
    assert "Tuzlu su …" in frame


@pytest.mark.parametrize(
    "answer",
    [
        # 7. tur denetimi: senaryonun doğru öncülü/ölçütü engelleme listesine takılıp anlatımdan
        # sonra dersi yeniden tetikliyordu.
        "Çünkü tuzlu su tankındaki su daha yoğun.",
        "Çünkü derinlik aynı ama tuzlu su daha yoğun.",
        "Çünkü iki tankta da derinlik aynı, tuzlu su daha yoğun.",
        "Çünkü tuzlu su daha yoğun, tatlı su değil.",
        "Çünkü aynı bardakta tuzlu su daha ağır.",
    ],
)
def test_sound_premises_after_the_lesson_do_not_repeat_it(answer: str) -> None:
    assert next_turn(DENSITY, answer, TEACH_AT).intent is ReplyIntent.ask_full_density


@pytest.mark.parametrize(
    "answer",
    [
        "Derinlik aynı ama tuzlu su daha yoğun, basınç aynı.",
        "Çünkü derinlik aynı ama geniş tank daha ağır.",
        "Çünkü tuzlu su değil, tatlı su daha yoğun.",
        "Derinlik aynı, yoğunluk önemsiz.",
    ],
)
def test_sound_premise_does_not_hide_a_wrong_belief(answer: str) -> None:
    assert next_turn(DENSITY, answer, TEACH_AT).intent is ReplyIntent.teach_density
