"""Senaryo içerik denetimi (K-032, 4. iş): yayına almadan önce bir görev belgesini sınar.

Şema (`scenario_schema`) biçimi doğrular; bu modül içeriği: Kiko'nun her sabit cümlesi senaryonun
kendi denetiminden geçmeli, sıvıya özgü ortak metinlere düşülmemeli (katı/gaz gibi "concepts"
profilinde her niyetin kendi cümlesi ve model hedefi olmalı), öğretmen metinleri eksiksiz olmalı.
Sorun listesi boşsa belge yayına uygundur; karar yine öğretmenindir.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.kiko_guard import check_reply
from app.ai.kiko_prompt import DEFAULT_SETTING, GOALS, SCRIPTED_INTENTS, ReplyIntent
from app.ai.kiko_replies import DETERMINISTIC_REPLIES
from app.simulation.scenario_model import ScenarioSpec

# Ortak cümlesi her senaryoya uyan niyetler ("Ben de emin değilim…", kapanış).
_GENERIC_SAFE = frozenset({ReplyIntent.answer_request, ReplyIntent.wrap_up})
# Ortak denetimde konu kelimesi aranan niyetler (kiko_guard._REQUIRED_TOPIC ile aynı küme).
_TOPIC_INTENTS = frozenset(
    {
        ReplyIntent.concede_and_transfer,
        ReplyIntent.hint_density,
        ReplyIntent.ask_density_reason,
        ReplyIntent.ask_full_density,
        ReplyIntent.restate_transfer,
    }
)
# Ortak (Derin Deniz) metni iki tanka özgü olan niyetler: başka ortamlı senaryo bunlara düşemez
# (denetci-33: "Su kulesi" belgesi cümlesiz "temiz" sayılıyordu, öğrenciye "iki tank" giderdi).
_TANK_WORDS = ("tank", "Derin Deniz")
_TANK_REPLIES = frozenset(
    i
    for i, texts in DETERMINISTIC_REPLIES.items()
    if any(w in t for t in texts for w in _TANK_WORDS)
)
_TANK_GOALS = frozenset(i for i, goal in GOALS.items() if any(w in goal for w in _TANK_WORDS))
_NEXT_STEP_KEYS = ("independent", "depth_support", "density_support", "no_depth", "no_density")


@dataclass(frozen=True)
class ReviewProblem:
    code: str  # guard_violation | missing_reply | missing_goal | missing_next_step | missing_topic
    detail: str
    intent: ReplyIntent | None = None


def review_scenario(spec: ScenarioSpec) -> list[ReviewProblem]:
    problems: list[ReviewProblem] = []
    for intent, texts in spec.replies.items():
        for index, text in enumerate(texts):
            violations = check_reply(text, intent, (), spec)
            if violations:
                codes = ",".join(v.value for v in violations)
                problems.append(
                    ReviewProblem("guard_violation", f"{index + 1}. cümle: {codes}", intent)
                )
    if spec.guard_profile != "concepts":
        if spec.setting == DEFAULT_SETTING:
            return problems  # Derin Deniz ortak metinlerin sahibidir
        for intent in _TANK_REPLIES - set(spec.replies):
            problems.append(ReviewProblem("missing_reply", "ortak cümle iki tanka özgü", intent))
        for intent in (_TANK_GOALS - SCRIPTED_INTENTS) - set(spec.goals):
            problems.append(ReviewProblem("missing_goal", "ortak hedef iki tanka özgü", intent))
        return problems
    for intent in ReplyIntent:
        if intent not in _GENERIC_SAFE and intent not in spec.replies:
            problems.append(ReviewProblem("missing_reply", "senaryoya özgü cümle yok", intent))
        if intent not in SCRIPTED_INTENTS and intent not in spec.goals:
            problems.append(ReviewProblem("missing_goal", "model hedefi yok", intent))
        if intent in _TOPIC_INTENTS and not spec.required_topics.get(intent):
            problems.append(ReviewProblem("missing_topic", "konu kelimeleri yok", intent))
    for key in _NEXT_STEP_KEYS:
        if key not in spec.next_steps:
            problems.append(ReviewProblem("missing_next_step", key))
    return problems
