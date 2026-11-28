"""ZEYNEP-BE-03: explainable, deterministic recommendation engine."""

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
        "duration_min": 5,
        "difficulty": "hard",
        "why_template": "Test içeriği.",
    }
    return ContentTwin.model_validate(base | kw)


CATALOG = [
    content("cnt_sivi_04", target_misconception=TAG, format="interactive_sim",
            duration_min=4, difficulty="medium"),
    content("cnt_sivi_long", target_misconception=TAG, format="interactive_sim",
            duration_min=15, difficulty="medium"),
    content("cnt_sivi_video", format="short_video", duration_min=3, difficulty="medium"),
    content("cnt_sivi_plain"),
    content("cnt_gaz_01", topic="gaz_basinci", target_misconception=TAG,
            format="interactive_sim", duration_min=2, difficulty="medium"),
]


def ids(recs) -> list[str]:
    return [r.content.content_id for r in recs]


def test_full_score_breakdown_for_ece() -> None:
    rec = score_content(ECE, CATALOG[0])
    points = {s.signal: s.points for s in rec.matched_signals}
    assert points == {
        SignalType.base: 10,
        SignalType.misconception_match: 45,
        SignalType.format_preference: 20,
        SignalType.attention_span_fit: 15,
        SignalType.difficulty_fit: 10,
    }
    assert rec.score == 100
    assert rec.why.startswith("Test içeriği.")


def test_duration_penalty_capped_at_minus_10() -> None:
    rec = score_content(ECE, content("cnt_sivi_x", duration_min=60))
    penalty = [s for s in rec.matched_signals if s.signal is SignalType.duration_penalty]
    assert penalty[0].points == -10
    assert rec.score == 0


def test_ece_first_recommendation_fits_six_minutes() -> None:
    recs = recommend(ECE, Topic.sivi_basinci, CATALOG, limit=5)
    assert ids(recs)[0] == "cnt_sivi_04"
    assert recs[0].content.duration_min <= 6
    assert all(r.why and r.matched_signals for r in recs)


def test_first_pick_promoted_to_fit_attention_span() -> None:
    # Long misconception content outscores short generic content, but must not be first.
    catalog = [CATALOG[1], content("cnt_sivi_short", duration_min=6, difficulty="easy")]
    recs = recommend(ECE, Topic.sivi_basinci, catalog, limit=2)
    assert recs[0].score < recs[1].score
    assert ids(recs) == ["cnt_sivi_short", "cnt_sivi_long"]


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
    # A lower-scoring item cannot jump ahead through similarity.
    boosted = recommend(ECE, Topic.sivi_basinci, CATALOG, 5, similarity={"cnt_sivi_plain": 1.0})
    assert ids(boosted)[0] == "cnt_sivi_04"


def test_limit_respected() -> None:
    assert len(recommend(ECE, Topic.sivi_basinci, CATALOG, limit=2)) == 2


def test_api_matches_contract_fixture() -> None:
    client = TestClient(create_app())
    r = client.post("/api/recommend", json={"student_id": "stu_ece_8a", "topic": "sivi_basinci"})
    body = RecommendResponse.model_validate(r.json())
    fixture = json.loads((FIXTURES / "recommend.response.json").read_text(encoding="utf-8"))
    assert body.recommendations[0].model_dump(mode="json") == fixture["recommendations"][0]
