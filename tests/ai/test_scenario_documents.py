"""K-032, 4. iş: senaryo bir JSON belgesidir; şema, yükleyici, içerik denetimi ve taslak servisi.

Öğretmen girdisinden kod ya da regex derlenmez; bilinmeyen alan, bilinmeyen kavram ve
KNOWN_MISCONCEPTIONS dışı etiket reddedilir. Model taslağı yalnız öneridir ve Kiko denetiminden
geçmeyen aday öğrenciye gidemez.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType

import pytest
from app.ai.config import AISettings
from app.ai.errors import AITimeoutError
from app.ai.kiko_guard import Violation
from app.ai.kiko_prompt import ReplyIntent
from app.ai.provider import LLMMessage
from app.ai.scenario_drafter import INTENT_BRIEF, ScenarioDrafter
from app.ai.scenario_review import review_scenario
from app.models import SimulationState
from app.simulation.scenario_schema import (
    MAX_DOCUMENT_BYTES,
    ScenarioDocument,
    dump_document,
    parse_document,
)
from app.simulation.scenarios import BATAKLIK, DATA_DIR, SCENARIOS, ZIRVE, load_scenarios
from app.simulation.state_machine import _classify
from pydantic import ValidationError

I = ReplyIntent  # noqa: E741
UNIQUE = list({s.scenario_id: s for s in SCENARIOS.values()}.values())


def _raw(scenario_id: str) -> dict[str, object]:
    data: dict[str, object] = json.loads((DATA_DIR / f"{scenario_id}.json").read_text())
    return data


# --- Şema ve yükleyici -------------------------------------------------------------------------
def test_every_scenario_is_loaded_from_its_json_file() -> None:
    files = sorted(p.stem for p in DATA_DIR.glob("*.json"))
    assert files == sorted(s.scenario_id for s in UNIQUE)
    assert SCENARIOS["derin_deniz_destekli_01"] is SCENARIOS["derin_deniz_baraj_01"]


@pytest.mark.parametrize("spec", UNIQUE, ids=lambda s: s.scenario_id)
def test_json_round_trip_is_lossless(spec: object) -> None:
    doc = ScenarioDocument.from_spec(spec)  # type: ignore[arg-type]
    assert parse_document(dump_document(doc)).to_spec() == spec
    # Dosyadaki metin kararlı biçimde: yeniden yazınca değişmiyor.
    path = DATA_DIR / f"{doc.scenario_id}.json"
    assert dump_document(doc) == path.read_text()


def test_unknown_field_is_rejected() -> None:
    data = _raw("zirve_balon_01") | {"script": "import os"}
    with pytest.raises(ValidationError):
        ScenarioDocument.model_validate(data)


def test_unknown_concept_is_rejected() -> None:
    data = _raw("zirve_balon_01")
    data["first"] = {**data["first"], "explains": "eval(open('x'))"}  # type: ignore[dict-item]
    with pytest.raises(ValidationError, match="bilinmeyen kavram"):
        ScenarioDocument.model_validate(data)


def test_unknown_misconception_tag_is_rejected() -> None:
    data = _raw("bataklik_kar_ayakkabisi_01") | {"target_misconception": "uydurma_etiket"}
    with pytest.raises(ValidationError, match="KNOWN_MISCONCEPTIONS"):
        ScenarioDocument.model_validate(data)


@pytest.mark.parametrize("word", ["(a+)+$", "çivi|.*", "Çivi", "iki kelime", ""])
def test_topic_words_are_plain_lowercase_words_not_regex(word: str) -> None:
    data = _raw("bataklik_kar_ayakkabisi_01")
    data["required_topics"] = {"concede_and_transfer": [word]}
    with pytest.raises(ValidationError):
        ScenarioDocument.model_validate(data)


def test_liquid_places_are_plain_words() -> None:
    data = _raw("dalgic_gol_01") | {"liquid_places": [["den.*z", "tuzlu"]]}
    with pytest.raises(ValidationError):
        ScenarioDocument.model_validate(data)


def test_oversized_document_is_rejected() -> None:
    with pytest.raises(ValueError, match="çok büyük"):
        parse_document("x" * (MAX_DOCUMENT_BYTES + 1))


def test_missing_teacher_phrases_fail_at_load() -> None:
    data = _raw("zirve_balon_01")
    data["first"] = {**data["first"], "with_phrase": ""}  # type: ignore[dict-item]
    with pytest.raises(ValueError, match="aşama ifadeleri eksik"):
        ScenarioDocument.model_validate(data).to_spec()


def test_loader_rejects_mismatched_file_name_and_duplicate_ids(tmp_path: Path) -> None:
    (tmp_path / "baska_ad.json").write_text((DATA_DIR / "zirve_balon_01.json").read_text())
    with pytest.raises(ValueError, match="dosya adı"):
        load_scenarios(tmp_path)
    (tmp_path / "baska_ad.json").unlink()
    data = _raw("zirve_balon_01") | {"other_ids": ["dalgic_gol_01"]}
    (tmp_path / "zirve_balon_01.json").write_text(json.dumps(data, ensure_ascii=False))
    (tmp_path / "dalgic_gol_01.json").write_text((DATA_DIR / "dalgic_gol_01.json").read_text())
    with pytest.raises(ValueError, match="yinelenen"):
        load_scenarios(tmp_path)


def test_a_new_scenario_runs_from_a_json_file_alone(tmp_path: Path) -> None:
    """Yeni görev = yeni dosya: kod değişmeden motor onu çalıştırır."""
    data = _raw("bataklik_kar_ayakkabisi_01") | {
        "scenario_id": "bataklik_kizak_01",
        "title": "Bataklık Geçidi: Kızak",
    }
    (tmp_path / "bataklik_kizak_01.json").write_text(json.dumps(data, ensure_ascii=False))
    spec = load_scenarios(tmp_path)["bataklik_kizak_01"]
    text = "Yüzey alanı büyüdükçe basınç azalır"
    assert _classify(SimulationState.depth_probe, text, spec).state is (
        SimulationState.density_transfer
    )


# --- İçerik denetimi ----------------------------------------------------------------------------
@pytest.mark.parametrize("spec", UNIQUE, ids=lambda s: s.scenario_id)
def test_published_scenarios_pass_content_review(spec: object) -> None:
    assert review_scenario(spec) == []  # type: ignore[arg-type]


def test_review_flags_leaking_reply_and_missing_texts() -> None:
    replies = dict(ZIRVE.replies)
    replies[I.defend_misconception] = ("Hava her yöne iter. Sence neden?",)
    del replies[I.teach_depth]
    goals = {k: v for k, v in ZIRVE.goals.items() if k is not I.probe_depth}
    steps = {k: v for k, v in ZIRVE.next_steps.items() if k != "no_density"}
    broken = replace(
        ZIRVE,
        replies=MappingProxyType(replies),
        goals=MappingProxyType(goals),
        next_steps=MappingProxyType(steps),
        required_topics=MappingProxyType({}),
    )
    codes = {(p.code, p.intent) for p in review_scenario(broken)}
    assert ("guard_violation", I.defend_misconception) in codes
    assert ("missing_reply", I.teach_depth) in codes
    assert ("missing_goal", I.probe_depth) in codes
    assert ("missing_next_step", None) in codes
    assert ("missing_topic", I.concede_and_transfer) in codes


# --- Taslak servisi -----------------------------------------------------------------------------
class FakeProvider:
    def __init__(self, answers: Sequence[str] = (), error: Exception | None = None) -> None:
        self._answers = list(answers)
        self._error = error
        self.calls: list[Sequence[LLMMessage]] = []

    @property
    def name(self) -> str:
        return "fake"

    def chat(
        self,
        messages: Sequence[LLMMessage],
        *,
        json_schema: Mapping[str, object] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 512,
    ) -> str:
        self.calls.append(messages)
        if self._error is not None:
            raise self._error
        return self._answers.pop(0)


SETTINGS = AISettings.from_env({"MOCK_MODE": "true"})


def test_drafts_are_checked_by_the_scenario_guard() -> None:
    provider = FakeProvider(
        [
            "Kiko: Hmm, bence ağırlıkları aynı olduğu için aynı batarlar. Sence neden farklı "
            "olsun?",
            "Bence Efe daha az batar çünkü ayakkabısı geniş. Sen ne dersin?",
        ]
    )
    draft = ScenarioDrafter(SETTINGS, [provider]).draft(BATAKLIK, [I.defend_misconception])
    (intent,) = draft.intents
    assert intent.accepted == (
        "Hmm, bence ağırlıkları aynı olduğu için aynı batarlar. Sence neden farklı olsun?",
    )
    rejected = [o for o in intent.options if not o.accepted]
    assert Violation.direct_answer in rejected[0].violations


def test_teacher_text_enters_the_prompt_as_tagged_data() -> None:
    provider = FakeProvider(["Merhaba! Sence ne olur?"])
    ScenarioDrafter(SETTINGS, [provider]).draft(ZIRVE, [I.probe_depth], options=1)
    system, user = provider.calls[0]
    assert ZIRVE.setting not in system.content
    assert ZIRVE.goals[I.probe_depth] not in system.content  # denetci-33 #6: hedef de veri
    assert user.content.startswith("<senaryo>")
    assert f"<hedef>{ZIRVE.goals[I.probe_depth]}</hedef>" in user.content


def test_brief_is_used_when_the_scenario_has_no_goal() -> None:
    provider = FakeProvider(["Bunu ben de bilmiyorum! Senin tahminin ne?"])
    ScenarioDrafter(SETTINGS, [provider]).draft(ZIRVE, [I.answer_request_transfer], options=1)
    assert INTENT_BRIEF[I.answer_request_transfer] in provider.calls[0][1].content


def test_model_failure_gives_an_empty_draft_with_its_error_code() -> None:
    provider = FakeProvider(error=AITimeoutError("zaman aşımı"))
    draft = ScenarioDrafter(SETTINGS, [provider]).draft(ZIRVE, [I.probe_depth])
    assert draft.intents[0].error == "ai_timeout"
    assert draft.intents[0].accepted == ()


def test_no_provider_means_no_fabricated_text() -> None:
    draft = ScenarioDrafter(SETTINGS, []).draft(ZIRVE, [I.probe_depth, I.teach_depth])
    assert all(d.error == "ai_unavailable" and not d.options for d in draft.intents)


def test_every_intent_has_a_brief() -> None:
    assert set(INTENT_BRIEF) == set(ReplyIntent)


def test_draft_prompt_names_the_misconception_kiko_defends() -> None:
    provider = FakeProvider(["Merhaba! Sence ne olur?"])
    ScenarioDrafter(SETTINGS, [provider]).draft(ZIRVE, [I.opening_misconception], options=1)
    assert "yalnız yukarı doğru etki eder" in provider.calls[0][1].content


def test_every_known_misconception_has_draft_text() -> None:
    from app.ai.scenario_drafter import MISCONCEPTION_TEXT
    from app.models import KNOWN_MISCONCEPTIONS

    assert set(MISCONCEPTION_TEXT) == set(KNOWN_MISCONCEPTIONS)


def test_two_question_draft_is_repaired_and_rechecked() -> None:
    provider = FakeProvider(
        [
            "Senin düşüncende balon şiştiğinde sadece üstüne doğru uzandığına emin misin? Şişen "
            "bir balonu yandan izlesek hangi yönlerde büyüdüğünü görürüz?"
        ]
    )
    draft = ScenarioDrafter(SETTINGS, [provider]).draft(ZIRVE, [I.probe_depth], options=1)
    assert draft.intents[0].accepted == (
        "Şişen bir balonu yandan izlesek hangi yönlerde büyüdüğünü görürüz?",
    )


@pytest.mark.parametrize(
    ("spec", "text", "intent"),
    [
        (
            BATAKLIK,
            "Benim bir tahminim var ama emin değilim. Bence katı basıncı yalnız ağırlığa bağlı "
            "değildir. Ne düşünüyorsun?",
            I.opening_misconception,
        ),
        (
            BATAKLIK,
            "Aynı ağırlıkta iki kâşifin batma derinliği farklı olabilir. Yüzey alanı farkı mı bunu "
            "etkiler?",
            I.easy_hint_depth,
        ),
        (
            ZIRVE,
            "Balonun şişmesini sağlayan kuvvet, yukarı doğru değil, dört bir etrafında hissedilen "
            "basınçtan kaynaklı. Düşün, balonun şişmesi için ne olmalı?",
            I.easy_hint_depth,
        ),
    ],
)
def test_live_draft_leaks_are_caught_by_the_chat_guard(
    spec: object, text: str, intent: ReplyIntent
) -> None:
    from app.ai.kiko_guard import check_reply

    assert Violation.direct_answer in check_reply(text, intent, (), spec)  # type: ignore[arg-type]


def test_opening_draft_must_state_the_misconception() -> None:
    off = (
        "Benim bir tahminim var ama emin değilim. Bence açık hava basıncı da etki eder. Ne dersin?"
    )
    provider = FakeProvider([off])
    draft = ScenarioDrafter(SETTINGS, [provider]).draft(ZIRVE, [I.opening_misconception], 1)
    assert Violation.off_goal in draft.intents[0].options[0].violations


@pytest.mark.parametrize("spec", UNIQUE, ids=lambda s: s.scenario_id)
def test_published_openings_state_their_misconception(spec: object) -> None:
    from app.ai.kiko_replies import reply_options

    for intent in (I.opening_misconception,):
        texts = reply_options(intent, spec.replies)  # type: ignore[attr-defined]
        assert any(not ScenarioDrafter._check(spec, intent, t) for t in texts)  # type: ignore[arg-type]


# --- denetci-33 / 33c kapanışları ---------------------------------------------------------------
def test_new_liquid_document_cannot_fall_back_to_tank_texts() -> None:
    from app.simulation.scenarios import DERIN_DENIZ

    tower = replace(DERIN_DENIZ, scenario_id="su_kulesi_01", setting="Su kulesinde iki musluk var.")
    codes = {(p.code, p.intent) for p in review_scenario(tower)}
    assert ("missing_reply", I.opening_misconception) in codes
    assert ("missing_goal", I.defend_misconception) in codes


def test_topic_and_misconception_prefix_must_match() -> None:
    data = _raw("bataklik_kar_ayakkabisi_01") | {
        "target_misconception": "gaz_basinci_sadece_yukari_etki_eder"
    }
    with pytest.raises(ValidationError, match="konusuyla uyuşmuyor"):
        ScenarioDocument.model_validate(data)


def test_other_ids_cannot_repeat_the_own_id() -> None:
    data = _raw("zirve_balon_01") | {"other_ids": ["zirve_balon_01"]}
    with pytest.raises(ValidationError, match="other_ids"):
        ScenarioDocument.model_validate(data)


def test_teacher_goal_is_tagged_data_in_drafts() -> None:
    provider = FakeProvider(["Merhaba! Sence ne olur?"])
    ScenarioDrafter(SETTINGS, [provider]).draft(BATAKLIK, [I.defend_misconception], 1)
    system, user = provider.calls[0]
    assert BATAKLIK.goals[I.defend_misconception] not in system.content
    assert "<hedef>" in user.content
