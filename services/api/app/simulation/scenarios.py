"""Senaryo kaydı: görevler veridir, motor aynı kalır (K-031, K-032).

Her görev `scenario_data/<scenario_id>.json` dosyasında durur: problem (Kiko'nun ortam cümlesi),
hedef yanılgı, iki aşamanın kavram denetleyicileri (adla), Kiko'nun senaryoya özgü cümleleri ve
model hedefleri, öğretmen "Sonraki adım" metinleri. Dosyalar açılışta `scenario_schema` ile katı
doğrulanır; bozuk ya da bilinmeyen alanlı dosya uygulamayı başlatmaz (sessiz varsayılan yok).

Yeni görev eklemek: bir JSON dosyası + `app.ai.scenario_review.review_scenario` temiz + test.
Senaryo metni öğretmen ya da içerik ekibi tarafından yazılır; model en fazla taslak önerir
(`app.ai.scenario_drafter`), öğretmen onaylar.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from app.simulation.scenario_model import GuardProfile, ScenarioSpec, StageRole, StageSpec
from app.simulation.scenario_schema import load_document

__all__ = [
    "BATAKLIK",
    "DALGIC",
    "DATA_DIR",
    "DERIN_DENIZ",
    "SCENARIOS",
    "ZIRVE",
    "GuardProfile",
    "ScenarioSpec",
    "StageRole",
    "StageSpec",
    "get_scenario",
    "load_scenarios",
]

DATA_DIR = Path(__file__).with_name("scenario_data")


def load_scenarios(directory: Path = DATA_DIR) -> dict[str, ScenarioSpec]:
    """Klasördeki bütün senaryo belgeleri; dosya adı kimlikle aynı olmalı, kimlikler tekil."""
    specs: dict[str, ScenarioSpec] = {}
    for path in sorted(directory.glob("*.json")):
        spec = load_document(path).to_spec()
        if path.stem != spec.scenario_id:
            raise ValueError(f"{path.name}: dosya adı senaryo kimliğiyle aynı olmalı")
        for scenario_id in (spec.scenario_id, *sorted(spec.other_ids)):
            if scenario_id in specs:
                raise ValueError(f"{path.name}: yinelenen senaryo kimliği {scenario_id}")
            specs[scenario_id] = spec
    return specs


SCENARIOS: Mapping[str, ScenarioSpec] = MappingProxyType(load_scenarios())

DERIN_DENIZ = SCENARIOS["derin_deniz_baraj_01"]
DALGIC = SCENARIOS["dalgic_gol_01"]
BATAKLIK = SCENARIOS["bataklik_kar_ayakkabisi_01"]
ZIRVE = SCENARIOS["zirve_balon_01"]


def get_scenario(scenario_id: str) -> ScenarioSpec:
    """Bilinmeyen kimlik KeyError: sessiz varsayılana düşülmez."""
    return SCENARIOS[scenario_id]
