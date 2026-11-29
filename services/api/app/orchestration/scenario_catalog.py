"""Scenario catalogue for GET /api/scenarios (contract 2.2, owner: Zeynep).

Every field comes from the registries; nothing is typed by hand here:
- which tasks the API can open and their performance type: `orchestration.services.SCENARIOS`
- task content (title, setting, stages, Kiko's opening, target misconception):
  Semra's specs, `app.simulation.scenarios.SCENARIOS` (scenario_data/*.json)

A task is listed only when both know it, so the UI never offers a task the API cannot start.
Assisted variants (`spec.other_ids` registered as assisted) are listed under their task.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.ai.kiko_prompt import ReplyIntent
from app.ai.kiko_replies import reply_options
from app.models import (
    ZONE_TOPIC,
    PerformanceType,
    ScenarioStage,
    ScenarioSummary,
    SimulationState,
    Zone,
)
from app.simulation.scenarios import SCENARIOS as SPECS
from app.simulation.scenarios import ScenarioSpec

TOPIC_ZONE = {topic: zone for zone, topic in ZONE_TOPIC.items()}


def _summary(scenario_id: str, spec: ScenarioSpec, assisted_ids: list[str]) -> ScenarioSummary:
    zone: Zone = TOPIC_ZONE[spec.topic]
    return ScenarioSummary(
        scenario_id=scenario_id,
        assisted_ids=assisted_ids,
        title=spec.title,
        topic=spec.topic,
        zone=zone,
        setting=spec.setting,
        opening=reply_options(ReplyIntent.opening_misconception, spec.replies)[0],
        stages=[
            ScenarioStage(state=SimulationState.depth_probe, title=spec.first.title),
            ScenarioStage(state=SimulationState.density_transfer, title=spec.second.title),
        ],
        misconception=spec.target_misconception,
    )


def list_scenarios(
    registered: Mapping[str, PerformanceType],
    specs: Mapping[str, ScenarioSpec] = SPECS,
) -> list[ScenarioSummary]:
    """`registered`: scenario_id -> performance type the API opens it with (registry order)."""
    out: list[ScenarioSummary] = []
    for scenario_id, performance in registered.items():
        spec = specs.get(scenario_id)
        if performance is not PerformanceType.independent or spec is None:
            continue
        assisted = sorted(
            other for other in spec.other_ids if registered.get(other) is PerformanceType.assisted
        )
        out.append(_summary(scenario_id, spec, assisted))
    return out
