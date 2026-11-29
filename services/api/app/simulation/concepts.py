"""Kavram denetleyicileri kaydı (K-031): senaryo aşamaları denetleyicileri adla seçer.

Bir denetleyici bir kez yazılır, testlenir ve birçok senaryoda kullanılır. Senaryo tanımı
(`scenarios.py`, ileride öğretmenin yazdığı JSON) yalnız bu adları taşır; kod içermez. Bilinmeyen
ad senaryo yüklenirken hata verir.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from types import MappingProxyType

from app.simulation import concepts_gas as gas
from app.simulation import concepts_solid as solid
from app.simulation import state_machine as sm

Concept = Callable[[str], bool]


def never(_text: str) -> bool:
    """Aşamada bu rol yok (ör. 1. aşamada "gerekçesiz tahmin")."""
    return False


CONCEPTS: Mapping[str, Concept] = MappingProxyType(
    {
        "never": never,
        # Sıvı basıncı, 1. aşama: derinlik
        "depth_equal": sm.explains_depth,  # aynı derinlikteki iki kap: basınç aynı
        "depth_increase": sm.explains_depth_increase,  # aynı suda iki derinlik: derinde fazla
        "depth_partial": sm.partial_depth,
        # Sıvı basıncı, 2. aşama: yoğunluk (tuzlu/tatlı su)
        "density_salt": sm.explains_density,
        "density_salt_direction": sm.predicts_salt_higher,
        "density_mentioned": sm.mentions_density,
        "depth_equal_restated": sm.restates_depth,
        "depth_increase_restated": sm.restates_depth_increase,
        "lake_size_reason": sm.size_claim,
        # Yanılgı ifadeleri (öğretmene giden olgu)
        "tank_shape_misconception": sm.tank_misconception,
        "equal_pressure_misconception": sm.equality_misconception,
        # Katı basıncı (Bataklık Geçidi): 1. aşama yüzey alanı, 2. aşama sivri çivi
        "area": solid.explains_area,
        "area_partial": solid.partial_area,
        "area_leak": solid.area_leak,
        "area_presence": solid.area_presence,
        "area_conclusion": solid.area_conclusion,
        "nail": solid.explains_nail,
        "nail_direction": solid.predicts_sharp,
        "area_mentioned": solid.mentions_area,
        "area_restated": solid.restates_area,
        "nail_leak": solid.nail_leak,
        "nail_conclusion": solid.nail_conclusion,
        "weight_only_misconception": solid.weight_misconception,
        # Gaz basıncı (Zirve Kampı): 1. aşama her yöne, 2. aşama zirvede açık hava basıncı
        "all_directions": gas.explains_all_directions,
        "directions_partial": gas.partial_directions,
        "directions_leak": gas.directions_leak,
        "directions_presence": gas.directions_presence,
        "directions_restated": gas.restates_directions,
        "summit": gas.explains_summit,
        "summit_altitude_only": gas.predicts_altitude,
        "air_pressure_mentioned": gas.mentions_air_pressure,
        "summit_leak": gas.summit_leak,
        "upward_misconception": gas.upward_misconception,
    }
)


def concept(name: str) -> Concept:
    """Kayıtlı denetleyici; bilinmeyen adda KeyError (sessiz varsayılan yok)."""
    return CONCEPTS[name]
