"""OYSS saf hesapları (ZEYNEP-BE-08/09). DB, HTTP ve AI yok.

- Öğrenci: aynı kazanımdaki puanlar ve maksimumlar ayrı toplanır, sonra bölünür
  (15/15 + 10/20 = 25/35).
- Sınıf: kazanım başına öğrenci oranlarının ortalaması; sonucu olmayan öğrenci hesaba girmez.
- En çok zorlanılan: eşik altı oranı ↓, ortalama ↑, kayıp puan ↓; en az 5 öğrencinin verisi gerekir.
- Öneri: eşik altı oranı ≥ %40 (ve ≥ 5 öğrenci) → sınıfla tekrar;
  aksi hâlde eşik altı varsa → çalışma.
Metinler "yanılgı", "teşhis", "başarısız" içermez (test: tests/integration/test_oyss.py).
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.models import ClassOutcomeStat, OutcomeAction, OutcomeScore, Topic
from app.oyss.parser import Question, tr_normalize

MIN_STUDENTS = 5
CLASS_REVIEW_SHARE = Decimal("0.4")
DEFAULT_THRESHOLD = 50
TOP_N = 3
FORBIDDEN_WORDS = ("yanılgı", "teşhis", "başarısız")

TopicOf = Callable[[str], Topic | None]


def exam_id_for(class_id: str, academic_year: str, course: str, exam_name: str) -> str:
    """Stable exam id: (class, academic year, course, exam name); Asıl/Mazeret already stripped."""
    key = "|".join([class_id, academic_year, tr_normalize(course), tr_normalize(exam_name)])
    return "exm_" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def outcome_key(text: str) -> str:
    return tr_normalize(text)


def student_outcomes(questions: Iterable[Question], topic_of: TopicOf) -> list[OutcomeScore]:
    groups: dict[str, list[Question]] = {}
    for q in questions:
        groups.setdefault(outcome_key(q.outcome), []).append(q)
    result = []
    for qs in groups.values():
        pts = sum((q.points for q in qs), Decimal(0))
        mx = sum((q.max_points for q in qs), Decimal(0))
        result.append(
            OutcomeScore(
                outcome=qs[0].outcome,
                topic=topic_of(qs[0].outcome),
                points=float(pts),
                max_points=float(mx),
                ratio=float(pts / mx),
                question_count=len(qs),
            )
        )
    return result


@dataclass(frozen=True)
class StudentResult:
    student_id: str
    outcomes: Sequence[OutcomeScore]


def _pct(x: Decimal) -> int:
    return int((x * 100).quantize(Decimal(1), rounding="ROUND_HALF_UP"))


def class_outcomes(
    results: Sequence[StudentResult], threshold: int, topic_of: TopicOf
) -> list[ClassOutcomeStat]:
    t = Decimal(threshold) / 100
    by_outcome: dict[str, list[tuple[str, OutcomeScore]]] = {}
    for r in results:
        for o in r.outcomes:
            by_outcome.setdefault(outcome_key(o.outcome), []).append((r.student_id, o))

    stats: list[tuple[tuple[Decimal, Decimal, Decimal], ClassOutcomeStat]] = []
    for rows in by_outcome.values():
        n = len(rows)
        ratios = [(sid, Decimal(str(o.points)) / Decimal(str(o.max_points))) for sid, o in rows]
        below = sorted(sid for sid, r in ratios if r < t)
        avg = sum((r for _, r in ratios), Decimal(0)) / n
        lost = sum(
            (Decimal(str(o.max_points)) - Decimal(str(o.points)) for _, o in rows), Decimal(0)
        )
        share = Decimal(len(below)) / n
        low_data = n < MIN_STUDENTS
        if not below:
            action = OutcomeAction.none
        elif not low_data and share >= CLASS_REVIEW_SHARE:
            action = OutcomeAction.class_review
        else:
            action = OutcomeAction.targeted_practice
        questions = max(o.question_count for _, o in rows)
        reason = (
            f"Eşik (%{threshold}) altı: {len(below)} / {n} öğrenci (%{_pct(share)}); "
            f"ortalama %{_pct(avg)}; {questions} soruya dayanıyor."
        )
        if low_data:
            reason += f" Veri {MIN_STUDENTS} öğrenciden az."
        first = rows[0][1]
        stat = ClassOutcomeStat(
            outcome=first.outcome,
            topic=topic_of(first.outcome),
            students_with_data=n,
            below_threshold=len(below),
            average_ratio=float(avg),
            question_count=questions,
            lost_points=float(lost),
            low_data=low_data,
            action=action,
            reason=reason,
            below_threshold_students=below,
        )
        stats.append(((-share, avg, -lost), stat))
    stats.sort(key=lambda s: s[0])
    return [s for _, s in stats]


def top_struggles(stats: Sequence[ClassOutcomeStat]) -> list[ClassOutcomeStat]:
    """Sıralı listeden ilk 3 uygun kazanım: yeterli veri ve en az bir eşik altı öğrenci."""
    return [s for s in stats if not s.low_data and s.below_threshold > 0][:TOP_N]


def coverage_text(roster_size: int, with_results: int) -> str:
    return f"Sınıf: {roster_size} öğrenci · sonucu yüklenen: {with_results}."
