"""Explainable, deterministic recommendation engine (ZEYNEP-BE-03, contract v2).

Only measured data is used: the student's active misconceptions and independent
score, plus the content's own metadata. Nothing a teacher would have to type in
(attention span, preferred formats) and no content duration (not measured).

Score (sum 100):
    +10 base (topic hard filter passed)
    +50 content targets one of the student's active misconceptions
    +25 difficulty fits the student's independent level
    +15 active format (interactive simulation / experiment): see it, test it

Ordering: score desc, similarity desc (tie-break only), content_id asc.
Pedagogical hard rule: topic must match the requested topic; similarity can only
break ties and never adds content that failed the hard filter. A content that
targets an active misconception always outranks one that does not (50 > 25 + 15).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from app.models import (
    ContentFormat,
    ContentTwin,
    Difficulty,
    MatchedSignal,
    Recommendation,
    SignalType,
    StudentTwin,
    Topic,
)

POINTS = {
    SignalType.base: 10,
    SignalType.misconception_match: 50,
    SignalType.difficulty_fit: 25,
    SignalType.active_format: 15,
}
ACTIVE_FORMATS = frozenset({ContentFormat.interactive_sim, ContentFormat.experiment})

DIFFICULTY_LABEL = {
    Difficulty.easy: "kolay",
    Difficulty.medium: "orta",
    Difficulty.hard: "zor",
}


def target_difficulty(independent_score: int) -> Difficulty:
    if independent_score < 30:
        return Difficulty.easy
    if independent_score < 70:
        return Difficulty.medium
    return Difficulty.hard


def score_content(twin: StudentTwin, content: ContentTwin) -> Recommendation:
    mastery = twin.topic_mastery.get(content.topic)
    active = mastery.active_misconceptions if mastery else []
    level = target_difficulty(mastery.independent_score if mastery else 0)

    signals = [MatchedSignal(signal=SignalType.base, points=10, detail="Konu eşleşmesi")]
    reasons: list[str] = []

    if content.target_misconception and content.target_misconception in active:
        signals.append(
            MatchedSignal(
                signal=SignalType.misconception_match,
                points=POINTS[SignalType.misconception_match],
                detail=content.target_misconception,
            )
        )
        reasons.append("şu an takıldığın yanılgıyı hedefliyor")
    if content.difficulty == level:
        signals.append(
            MatchedSignal(
                signal=SignalType.difficulty_fit,
                points=POINTS[SignalType.difficulty_fit],
                detail=content.difficulty.value,
            )
        )
        reasons.append(f"seviyene uygun ({DIFFICULTY_LABEL[content.difficulty]})")
    if content.format in ACTIVE_FORMATS:
        signals.append(
            MatchedSignal(
                signal=SignalType.active_format,
                points=POINTS[SignalType.active_format],
                detail=content.format.value,
            )
        )
        reasons.append("deneyerek görmeni sağlıyor")

    why = content.why_template
    if reasons:
        why = f"{why} İçerik {', '.join(reasons)}."
    return Recommendation(
        content=content,
        score=sum(s.points for s in signals),
        why=why[:400],
        matched_signals=signals,
    )


def recommend(
    twin: StudentTwin,
    topic: Topic,
    contents: Sequence[ContentTwin],
    limit: int,
    similarity: Mapping[str, float] | None = None,
) -> list[Recommendation]:
    sim = similarity or {}
    candidates = [c for c in contents if c.topic == topic]  # hard filter
    ranked = sorted(
        (score_content(twin, c) for c in candidates),
        key=lambda r: (-r.score, -sim.get(r.content.content_id, 0.0), r.content.content_id),
    )
    return ranked[:limit]
