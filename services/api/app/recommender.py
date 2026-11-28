"""Explainable, deterministic recommendation engine (ZEYNEP-BE-03).

Score (AGENTS.md):
    +10 base (topic hard filter passed)
    +45 content targets one of the student's active misconceptions
    +20 format is in the student's preferred formats
    +15 duration fits the attention span
    +10 difficulty fits the student's independent level
    -1 per minute over the attention span, capped at -10

Ordering: score desc, duration asc, content_id asc. An optional vector
similarity map may only break ties *inside* the same score and never adds
content that failed the pedagogical hard filters.

Pedagogical hard rules:
    - topic must match the requested topic
    - if any candidate fits the attention span, the first recommendation fits it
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
    SignalType.misconception_match: 45,
    SignalType.format_preference: 20,
    SignalType.attention_span_fit: 15,
    SignalType.difficulty_fit: 10,
}
MAX_DURATION_PENALTY = 10

FORMAT_LABEL = {
    ContentFormat.short_video: "kısa video",
    ContentFormat.interactive_sim: "etkileşimli simülasyon",
    ContentFormat.reading: "okuma",
    ContentFormat.quiz: "quiz",
    ContentFormat.experiment: "deney",
}


def target_difficulty(independent_score: int) -> Difficulty:
    if independent_score < 30:
        return Difficulty.easy
    if independent_score < 70:
        return Difficulty.medium
    return Difficulty.hard


def score_content(twin: StudentTwin, content: ContentTwin) -> Recommendation:
    profile = twin.learning_profile
    mastery = twin.topic_mastery.get(content.topic)
    active = mastery.active_misconceptions if mastery else []
    level = target_difficulty(mastery.independent_score if mastery else 0)
    span = profile.attention_span_min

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
    if content.format in profile.preferred_formats:
        signals.append(
            MatchedSignal(
                signal=SignalType.format_preference,
                points=POINTS[SignalType.format_preference],
                detail=content.format.value,
            )
        )
        reasons.append(f"tercih edilen formatta ({FORMAT_LABEL[content.format]})")
    if content.duration_min <= span:
        signals.append(
            MatchedSignal(
                signal=SignalType.attention_span_fit,
                points=POINTS[SignalType.attention_span_fit],
                detail=f"{content.duration_min} dk <= {span} dk",
            )
        )
        reasons.append(f"{content.duration_min} dk ile dikkat süresine ({span} dk) uygun")
    else:
        penalty = min(MAX_DURATION_PENALTY, content.duration_min - span)
        signals.append(
            MatchedSignal(
                signal=SignalType.duration_penalty,
                points=-penalty,
                detail=f"{content.duration_min} dk > {span} dk",
            )
        )
        reasons.append(f"{content.duration_min} dk, dikkat süresinden ({span} dk) uzun")
    if content.difficulty == level:
        signals.append(
            MatchedSignal(
                signal=SignalType.difficulty_fit,
                points=POINTS[SignalType.difficulty_fit],
                detail=content.difficulty.value,
            )
        )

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
        key=lambda r: (
            -r.score,
            -sim.get(r.content.content_id, 0.0),
            r.content.duration_min,
            r.content.content_id,
        ),
    )

    span = twin.learning_profile.attention_span_min
    if ranked and ranked[0].content.duration_min > span:
        fit = next((r for r in ranked if r.content.duration_min <= span), None)
        if fit is not None:
            ranked.remove(fit)
            ranked.insert(0, fit)

    return ranked[:limit]
