"""ZEYNEP-BE-03 (contract v2): explainable, deterministic recommendation engine.

No teacher-entered profile and no content duration: only the student's measured
misconceptions / independent score and the content's own metadata.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import ContentTwin, RecommendResponse, SignalType, StudentTwin, Topic
from app.recommender import recommend, score_content

FIXTURES = Path(__file__).resolve().parents[2] / "packages" / "contracts" / "fixtures"
ECE = StudentTwin.model_validate_json(
    (FIXTURES / "student_twin.initial.json").read_text(encoding="utf-8")
)
TAG = "sivi_basinci_kap_sekline_baglidir"


def content(cid: str, **kw) -> ContentTwin:
    base = {
        "content_id": cid,
        "title": cid,
        "source_platform": "Test",
        "url": "https://example.org/" + cid,
        "topic": "sivi_basinci",
        "target_misconception": None,
        "format": "reading",
        "difficulty": "hard",
        "why_template": "Test içeriği.",
    }
    return ContentTwin.model_validate(base | kw)


CATALOG = [
    content("cnt_sivi_04", target_misconception=TAG, format="interactive_sim", difficulty="medium"),
    content("cnt_sivi_video", target_misconception=TAG, format="short_video", difficulty="easy"),
    content("cnt_sivi_sim", format="interactive_sim", difficulty="medium"),
    content("cnt_sivi_plain"),
    content(
        "cnt_gaz_01",
        topic="gaz_basinci",
        target_misconception=TAG,
        format="interactive_sim",
        difficulty="medium",
    ),
]


def ids(recs) -> list[str]:
    return [r.content.content_id for r in recs]


def test_full_score_breakdown_for_ece() -> None:
    rec = score_content(ECE, CATALOG[0])
    points = {s.signal: s.points for s in rec.matched_signals}
    assert points == {
        SignalType.base: 10,
        SignalType.misconception_match: 50,
        SignalType.difficulty_fit: 25,
        SignalType.active_format: 15,
    }
    assert rec.score == 100
    assert rec.why.startswith("Test içeriği.") and "yanılgıyı hedefliyor" in rec.why


def test_no_profile_or_duration_signals_exist() -> None:
    names = {s.value for s in SignalType}
    assert names == {"base", "misconception_match", "difficulty_fit", "active_format"}
    assert "learning_profile" not in StudentTwin.model_fields
    assert "duration_min" not in ContentTwin.model_fields


def test_ece_first_recommendation_targets_her_active_misconception() -> None:
    recs = recommend(ECE, Topic.sivi_basinci, CATALOG, limit=5)
    assert ids(recs)[0] == "cnt_sivi_04"
    assert (
        recs[0].content.target_misconception
        in ECE.topic_mastery["sivi_basinci"].active_misconceptions
    )
    assert all(r.why and r.matched_signals for r in recs)


def test_misconception_match_always_outranks_non_targeting_content() -> None:
    # Worst targeting content (wrong level, passive format) vs best non-targeting one.
    weak_target = content("cnt_sivi_a", target_misconception=TAG, difficulty="hard")
    strong_other = content("cnt_sivi_b", format="experiment", difficulty="medium")
    recs = recommend(ECE, Topic.sivi_basinci, [strong_other, weak_target], limit=2)
    assert ids(recs) == ["cnt_sivi_a", "cnt_sivi_b"]
    assert recs[0].score == 60 and recs[1].score == 50


def test_without_active_misconception_level_and_format_decide() -> None:
    after = StudentTwin.model_validate_json(
        (FIXTURES / "student_twin.after_demo.json").read_text(encoding="utf-8")
    )  # misconception resolved, independent 70 -> target difficulty "hard"
    recs = recommend(after, Topic.sivi_basinci, CATALOG, limit=5)
    assert all(
        s.signal is not SignalType.misconception_match for r in recs for s in r.matched_signals
    )
    assert ids(recs)[0] == "cnt_sivi_plain"  # hard = her new level


def test_deterministic_regardless_of_input_order() -> None:
    expected = recommend(ECE, Topic.sivi_basinci, CATALOG, limit=5)
    for seed in range(5):
        shuffled = CATALOG[:]
        random.Random(seed).shuffle(shuffled)
        assert recommend(ECE, Topic.sivi_basinci, shuffled, limit=5) == expected


def test_topic_hard_filter_beats_similarity() -> None:
    recs = recommend(ECE, Topic.sivi_basinci, CATALOG, limit=10, similarity={"cnt_gaz_01": 1.0})
    assert "cnt_gaz_01" not in ids(recs)


def test_similarity_only_breaks_ties() -> None:
    a = content("cnt_sivi_a")
    b = content("cnt_sivi_b")
    assert ids(recommend(ECE, Topic.sivi_basinci, [a, b], 2)) == ["cnt_sivi_a", "cnt_sivi_b"]
    tied = recommend(ECE, Topic.sivi_basinci, [a, b], 2, similarity={"cnt_sivi_b": 0.9})
    assert ids(tied) == ["cnt_sivi_b", "cnt_sivi_a"]
    boosted = recommend(ECE, Topic.sivi_basinci, CATALOG, 5, similarity={"cnt_sivi_plain": 1.0})
    assert ids(boosted)[0] == "cnt_sivi_04"


def test_limit_respected() -> None:
    assert len(recommend(ECE, Topic.sivi_basinci, CATALOG, limit=2)) == 2


def test_contract_example_is_what_the_engine_produces() -> None:
    """The fixture is a contract example built from contract examples, not from the seed."""
    fixture = json.loads((FIXTURES / "recommend.response.json").read_text(encoding="utf-8"))
    example = ContentTwin.model_validate_json(
        (FIXTURES / "content_twin.example.json").read_text(encoding="utf-8")
    )
    [rec] = recommend(ECE, Topic.sivi_basinci, [example], limit=1)
    assert rec.model_dump(mode="json") == fixture["recommendations"][0]


def test_api_returns_valid_explainable_recommendations() -> None:
    """Checks shape and rules, not exact seed content (seed content changes over time)."""
    client = TestClient(create_app())
    r = client.post("/api/recommend", json={"student_id": "stu_ece_8a", "topic": "sivi_basinci"})
    body = RecommendResponse.model_validate(r.json())
    assert body.recommendations, "seed must contain liquid-pressure content"
    first = body.recommendations[0]
    assert first.content.topic is Topic.sivi_basinci
    assert first.why and first.matched_signals[0].signal is SignalType.base
    assert first.score == sum(s.points for s in first.matched_signals)
    scores = [rec.score for rec in body.recommendations]
    assert scores == sorted(scores, reverse=True)
    if any(rec.content.target_misconception == TAG for rec in body.recommendations):
        assert first.content.target_misconception == TAG
