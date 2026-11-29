"""Konuşma özeti: şablon, model yok (K-021 S-4).

Durum makinesinin oynatmasıyla aşamalar, Kiko'nun verdiği destek ve aşamayı geçiren öğrenci
cümlesi çıkarılır. Öğrenci cümleleri birebir alıntıdır; Kiko'nun kendi tahmini öğrenciye
atfedilmez (özet metni Kiko'nun sözlerini hiç içermez).
"""

from __future__ import annotations

from app.ai.kiko_prompt import ReplyIntent
from app.ai.teacher.analytics import STAGE_LABELS
from app.ai.teacher.context import SessionSummary, StageSummary
from app.models import ChatRole, SimulationState
from app.orchestration.ports import SimulationSession
from app.simulation.scenarios import SCENARIOS as SCENARIO_SPECS
from app.simulation.state_machine import replay

_SUPPORT_LABELS: dict[ReplyIntent, str] = {
    ReplyIntent.probe_depth: "yönlendirici soru",
    ReplyIntent.easy_hint_depth: "kolay ipucu",
    ReplyIntent.teach_depth: "kural anlatımı",
    ReplyIntent.hint_density: "yoğunluk ipucu sorusu",
    ReplyIntent.easy_hint_density: "kolay ipucu",
    ReplyIntent.teach_density: "kural anlatımı",
    ReplyIntent.ask_full_density: "tam cümle isteği",
}
_STAGE_OF = {
    SimulationState.depth_probe: "depth",
    SimulationState.density_transfer: "density",
}


def _support_text(counts: dict[str, int]) -> list[str]:
    return [f"{n} {label}" for label, n in counts.items()]


def summarize_session(session: SimulationSession) -> SessionSummary:
    students = [m.text for m in session.transcript if m.role is ChatRole.student]
    support: dict[str, dict[str, int]] = {"depth": {}, "density": {}}
    reached: dict[str, int] = {}
    quotes: dict[str, str] = {}
    answers = 0
    spec = SCENARIO_SPECS.get(session.scenario_id)
    labels = (
        {"depth": f"{spec.first.title} aşaması", "density": f"{spec.second.title} aşaması"}
        if spec
        else STAGE_LABELS
    )
    for step in replay(students, spec):
        if step.before is not SimulationState.misconception_present:
            answers += 1
        stage = _STAGE_OF.get(step.before)
        if stage is None:
            continue
        label = _SUPPORT_LABELS.get(step.turn.intent)
        if step.turn.intent is ReplyIntent.hint_density and spec is not None:
            label = f"{spec.second.title.lower()} ipucu sorusu"
        if label:
            bucket = support[stage]
            bucket[label] = bucket.get(label, 0) + 1
        if step.turn.state is not step.before and stage not in reached:
            reached[stage] = answers
            quotes[stage] = step.text

    stages = [
        StageSummary(
            stage=stage,
            label=labels[stage],
            reached_at_answer=reached.get(stage),
            support=_support_text(support[stage]),
            quote=quotes.get(stage),
        )
        for stage in ("depth", "density")
    ]
    return SessionSummary(
        session_id=session.session_id,
        student_id=session.student_id,
        student_answers=answers,
        stages=stages,
        text=_summary_text(answers, stages),
    )


def _summary_text(answers: int, stages: list[StageSummary]) -> str:
    parts = [f"Öğrenci {answers} cevap verdi."]
    for st in stages:
        if st.reached_at_answer is None:
            parts.append(f"{st.label} geçilmedi.")
        else:
            parts.append(f"{st.label} {st.reached_at_answer}. cevapta geçildi.")
        if st.support:
            parts.append(f"Bu aşamada Kiko'nun desteği: {', '.join(st.support)}.")
    return " ".join(parts)
