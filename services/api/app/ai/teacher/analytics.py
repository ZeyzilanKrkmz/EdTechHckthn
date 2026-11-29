"""Sınıf analizi ve öğrenci zaman çizelgesi: saf, deterministik fonksiyonlar (K-021 S-2).

Model kullanılmaz; ekrandaki her sayı buradan gelir (K-021 ilke 2). Ayrıca öğretmen
asistanının cümlelerine dayanak olan olgular (`facts`) da buradan üretilir.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from app.ai.kiko_prompt import ReplyIntent
from app.ai.teacher.context import (
    ClassContext,
    ClassNextStep,
    ClassOverview,
    GroupKey,
    MisconceptionShare,
    Share,
    StageDifficulty,
    StudentGroup,
    StudentTimeline,
)
from app.models import ChatRole, LearningEvidence, PerformanceType, TeacherFlag, Topic
from app.orchestration.ports import SimulationSession
from app.simulation.scenarios import SCENARIOS as SCENARIO_SPECS
from app.simulation.state_machine import replay

# Sınıf analizi bugün Derin Deniz görevine göre kurulur (kap şekli yanılgısı, iki aşama).
# Dalgıç gibi diğer senaryolar oturum özetinde doğru oynatılır; sınıf grubuna girmeleri
# senaryo başına yanılgı grubu gerektirir (GELECEK: çok senaryolu sınıf analizi).
SCENARIOS = frozenset({"derin_deniz_baraj_01", "derin_deniz_destekli_01"})
_PROBES_AS_SUPPORT = 2  # evaluator ile aynı eşik (K-013)
_DEPTH_SUPPORT = frozenset({ReplyIntent.easy_hint_depth, ReplyIntent.teach_depth})
_DENSITY_SUPPORT = frozenset(
    {
        ReplyIntent.hint_density,
        ReplyIntent.easy_hint_density,
        ReplyIntent.teach_density,
        ReplyIntent.ask_full_density,
    }
)

GROUP_LABELS: dict[GroupKey, str] = {
    GroupKey.independent: "İpucusuz çözenler",
    GroupKey.supported: "Destekle çözenler",
    GroupKey.not_resolved: "Yanılgısı sürenler",
    GroupKey.no_evidence: "Henüz görevi denemeyenler",
}
STAGE_LABELS = {"depth": "Derinlik aşaması", "density": "Yoğunluk aşaması"}


def latest_by_student(
    evidences: Iterable[LearningEvidence], topic: Topic
) -> dict[str, LearningEvidence]:
    """Öğrenci başına konudaki son kanıt (liste kronolojik varsayılır)."""
    latest: dict[str, LearningEvidence] = {}
    for ev in evidences:
        if ev.topic is topic:
            latest[ev.student_id] = ev
    return latest


def group_of(ev: LearningEvidence | None) -> GroupKey:
    if ev is None:
        return GroupKey.no_evidence
    if not ev.misconception_resolved:
        return GroupKey.not_resolved
    if ev.performance_type is PerformanceType.assisted:
        return GroupKey.supported
    return GroupKey.independent


@dataclass(frozen=True)
class SessionSupport:
    depth: bool
    density: bool


def session_support(session: SimulationSession) -> SessionSupport:
    """Bu oturumda hangi aşamada destek alındı (sohbetle aynı oynatma, evaluator ile aynı eşik)."""
    students = (m.text for m in session.transcript if m.role is ChatRole.student)
    probes = 0
    depth = density = False
    for step in replay(students, SCENARIO_SPECS.get(session.scenario_id)):
        intent = step.turn.intent
        probes += intent is ReplyIntent.probe_depth
        depth = depth or intent in _DEPTH_SUPPORT
        density = density or intent in _DENSITY_SUPPORT
    return SessionSupport(depth=depth or probes >= _PROBES_AS_SUPPORT, density=density)


def _stages(ctx: ClassContext) -> list[StageDifficulty]:
    by_student: dict[str, SessionSupport] = {}
    for session in ctx.sessions:
        if session.scenario_id not in SCENARIOS or session.topic is not ctx.topic:
            continue
        support = session_support(session)
        seen = by_student.get(session.student_id)
        by_student[session.student_id] = (
            support
            if seen is None
            else SessionSupport(seen.depth or support.depth, seen.density or support.density)
        )
    total = len(by_student)
    return [
        StageDifficulty(
            stage="depth",
            label=STAGE_LABELS["depth"],
            supported=Share(count=sum(s.depth for s in by_student.values()), total=total),
            student_ids=[sid for sid, s in by_student.items() if s.depth],
        ),
        StageDifficulty(
            stage="density",
            label=STAGE_LABELS["density"],
            supported=Share(count=sum(s.density for s in by_student.values()), total=total),
            student_ids=[sid for sid, s in by_student.items() if s.density],
        ),
    ]


def _next_steps(
    groups: dict[GroupKey, list[str]], stages: list[StageDifficulty]
) -> list[ClassNextStep]:
    """En fazla üç öneri; sayılar hesaptan, yalnız sayısı olan durumlar (K-021 S-3)."""
    density = next(s for s in stages if s.stage == "density").supported
    candidates: list[tuple[int, ClassNextStep]] = []
    if groups[GroupKey.not_resolved]:
        ids = groups[GroupKey.not_resolved]
        candidates.append(
            (
                len(ids),
                ClassNextStep(
                    text=(
                        f"{len(ids)} öğrencide kap şekli yanılgısı sürüyor: genişliği farklı, su "
                        "yüksekliği aynı iki kabı birlikte karşılaştırın; ardından ipucu vermeden "
                        "tahminlerini ve gerekçelerini isteyin."
                    ),
                    student_ids=ids,
                    basis="groups.not_resolved",
                ),
            )
        )
    if density.count:
        candidates.append(
            (
                density.count,
                ClassNextStep(
                    text=(
                        f"{density.count} öğrenci yoğunluk aşamasında destek aldı "
                        f"({density.count}/{density.total}): aynı derinlikte tatlı ve tuzlu suyu "
                        "gösteren görsel bir örnekle sınıfta ele alın."
                    ),
                    student_ids=[],
                    basis="stages.density",
                ),
            )
        )
    if groups[GroupKey.supported]:
        ids = groups[GroupKey.supported]
        candidates.append(
            (
                len(ids),
                ClassNextStep(
                    text=(
                        f"{len(ids)} öğrenci destekle çözdü: ipucu vermeden yeni bir örnekte "
                        "tahminlerini ve gerekçelerini isteyin."
                    ),
                    student_ids=ids,
                    basis="groups.supported",
                ),
            )
        )
    if groups[GroupKey.no_evidence]:
        ids = groups[GroupKey.no_evidence]
        candidates.append(
            (
                len(ids),
                ClassNextStep(
                    text=f"{len(ids)} öğrenci henüz görevi denemedi: Kiko görevini atayın.",
                    student_ids=ids,
                    basis="groups.no_evidence",
                ),
            )
        )
    if groups[GroupKey.independent]:
        ids = groups[GroupKey.independent]
        candidates.append(
            (
                len(ids),
                ClassNextStep(
                    text=(
                        f"{len(ids)} öğrenci ipucusuz çözdü: farklı bir bağlamda kısa bir "
                        "doğrulama yapın (tek oturum ustalık değildir)."
                    ),
                    student_ids=ids,
                    basis="groups.independent",
                ),
            )
        )
    candidates.sort(key=lambda c: -c[0])  # sıralama kararlı: eşitlikte yukarıdaki öncelik
    return [step for _, step in candidates[:3]]


def class_overview(ctx: ClassContext) -> ClassOverview:
    student_ids = [t.student_id for t in ctx.twins]
    latest = latest_by_student(ctx.evidences, ctx.topic)
    groups: dict[GroupKey, list[str]] = {key: [] for key in GroupKey}
    for sid in student_ids:
        groups[group_of(latest.get(sid))].append(sid)

    tags: dict[str, int] = {}
    for twin in ctx.twins:
        mastery = twin.topic_mastery.get(ctx.topic)
        for tag in mastery.active_misconceptions if mastery else []:
            tags[tag] = tags.get(tag, 0) + 1
    misconceptions = [
        MisconceptionShare(topic=ctx.topic, tag=tag, share=Share(count=n, total=len(student_ids)))
        for tag, n in sorted(tags.items(), key=lambda kv: (-kv[1], kv[0]))
    ]
    stages = _stages(ctx)
    review = [
        ev.evidence_id
        for ev in ctx.evidences
        if ev.topic is ctx.topic and ev.teacher_flag is TeacherFlag.needs_teacher_review
    ]
    return ClassOverview(
        class_id=ctx.class_id,
        class_name=ctx.class_name,
        is_sample=ctx.is_sample,
        topic=ctx.topic,
        students=len(student_ids),
        with_evidence=Share(
            count=sum(1 for sid in student_ids if sid in latest), total=len(student_ids)
        ),
        misconceptions=misconceptions,
        groups=[
            StudentGroup(key=key, label=GROUP_LABELS[key], student_ids=groups[key])
            for key in GroupKey
        ],
        stages=stages,
        review_queue=review,
        next_steps=_next_steps(groups, stages),
    )


def confidence_sentence(evidences: list[LearningEvidence]) -> str:
    """ "1 kanıt, ipucusuz" / "3 kanıt, 2'si destekli": tek kanıt ustalık gibi sunulmaz."""
    if not evidences:
        return "Henüz kanıt yok."
    assisted = sum(ev.performance_type is PerformanceType.assisted for ev in evidences)
    n = len(evidences)
    if assisted == 0:
        return f"{n} kanıt, ipucusuz." if n > 1 else "1 kanıt, ipucusuz (tek oturum)."
    if assisted == n:
        return f"{n} kanıt, hepsi destekli." if n > 1 else "1 kanıt, destekli (tek oturum)."
    return f"{n} kanıt, {assisted}'i destekli."


def student_timeline(ctx: ClassContext, student_id: str) -> StudentTimeline:
    twin = next((t for t in ctx.twins if t.student_id == student_id), None)
    if twin is None:
        raise KeyError(student_id)
    evidences = [ev for ev in ctx.evidences if ev.student_id == student_id]
    mastery = twin.topic_mastery.get(ctx.topic)
    return StudentTimeline(
        student_id=student_id,
        name=twin.name,
        evidence_ids=[ev.evidence_id for ev in evidences],
        confidence=confidence_sentence([ev for ev in evidences if ev.topic is ctx.topic]),
        active_misconceptions=list(mastery.active_misconceptions) if mastery else [],
    )
