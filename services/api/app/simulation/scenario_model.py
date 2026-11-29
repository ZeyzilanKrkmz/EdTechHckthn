"""Senaryo veri modeli (K-031/K-032): bir görev, kavram adları ve metinlerden oluşan veridir.

Senaryolar `scenario_data/*.json` dosyalarında durur ve `scenario_schema` ile doğrulanarak
yüklenir; bu modül yalnız motorun okuduğu değişmez biçimi tanımlar. Kavram denetleyicileri
`concepts.CONCEPTS` kaydından adla seçilir; bilinmeyen ad yüklemede hata verir.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Literal

from app.ai.kiko_prompt import ReplyIntent
from app.models import Topic
from app.simulation.concepts import Concept, concept

# Kiko denetiminin hangi cevabı "sızıntı" sayacağı (kiko_guard): Derin Deniz'de "basınç aynı",
# dalgıçta "derinde basınç fazla" hedef cevaptır.
GuardProfile = Literal["tank", "diver", "concepts"]
StageRole = Literal["explains", "partial", "predicts", "mentions", "restates"]


@dataclass(frozen=True)
class StageSpec:
    """Bir aşamanın kavram denetleyicileri (adla, `concepts.CONCEPTS`) ve öğretmen dili.

    Kontrat iki aşama adı taşır (`depth_probe`, `density_transfer`); her senaryo bu iki yuvaya
    kendi kavramını koyar. Roller: `explains` aşamayı geçirir; `partial` (1. aşama) yönlendirici
    soru; `predicts` (2. aşama) gerekçesiz doğru yön → "neden?"; `mentions` (2. aşama) kavram var
    ama tam açıklama yok → "tek cümle yaz"; `restates` (2. aşama) 1. aşamayı tekrar → aynı soru.
    `blockers` doğruysa açıklama ve gerekçesiz tahmin sayılmaz.
    """

    explains: str
    # Öğretmen metninde aşamanın adı ve ekli biçimleri (Türkçe ek üretmek yerine elle yazılır).
    title: str  # "Derinlik"
    with_phrase: str = ""  # 1. aşama: "derinlikle" (yanılgıyı … düzeltti)
    at_phrase: str = ""  # 1. aşama: "Derinlikte" (… 1 yönlendirici soru soruldu)
    for_phrase: str = ""  # 1. aşama: "derinlik için" (… N yönlendirici sorudan)
    question_phrase: str = ""  # 2. aşama: "yoğunluk sorusunu"
    hint_phrase: str = ""  # 2. aşama: "yoğunluk ipucu sorusundan"
    partial: str = "never"
    predicts: str = "never"
    mentions: str = "never"
    restates: str = "never"
    blockers: tuple[str, ...] = ()
    # Kiko denetimi ("concepts" profili): aşamanın kuralını ya da sonucunu söyleyen cümle
    # (`leak`) ve kural anlatımında bile söylenmeyecek sonuç (`conclusion`).
    leak: str = "never"
    conclusion: str = "never"
    # Model metni (savunma, yönlendirici soru) için daha katı sızıntı denetleyicisi; boşsa `leak`.
    strict_leak: str = "never"

    def __post_init__(self) -> None:
        for name in (
            self.explains,
            self.partial,
            self.predicts,
            self.mentions,
            self.restates,
            self.leak,
            self.conclusion,
            self.strict_leak,
        ):
            concept(name)  # bilinmeyen ad yüklemede hata verir
        for name in self.blockers:
            concept(name)

    def holds(self, role: StageRole, text: str) -> bool:
        return concept(getattr(self, role))(text)


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: str
    title: str
    topic: Topic
    target_misconception: str  # KNOWN_MISCONCEPTIONS içinden
    setting: str  # Kiko'nun sistem talimatındaki senaryo cümlesi
    first: StageSpec  # kontratta `depth_probe`
    second: StageSpec  # kontratta `density_transfer`
    misconception: str  # öğrencinin yanılgıyı savunduğunu tanıyan denetleyici (öğretmen olgusu)
    guard_profile: GuardProfile = "tank"
    # Bağımsız çözümde "gaz basıncına hazır" önerisi (TeacherFlag.ready_for_gaz_basinci) yalnız
    # sıvı basıncı görevinde anlamlıdır; diğer konularda öğretmen incelemesi önerilir.
    suggests_gas_next: bool = False
    # "concepts" profilinde niyetin konusu: bu kelimelerden biri (küçük harf, kelimenin başı)
    # geçmezse cevap hedeften sapmıştır. Düz kelime listesidir, regex değil (öğretmen girdisi).
    required_topics: Mapping[ReplyIntent, tuple[str, ...]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    goals: Mapping[ReplyIntent, str] = field(default_factory=lambda: MappingProxyType({}))
    replies: Mapping[ReplyIntent, tuple[str, ...]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    next_steps: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    # 2. aşamada yer → sıvı eşanlamlıları, ekleriyle: ("deniz", "tuzlu") "denizde" → "tuzlu suda".
    # Düz kelime çiftidir, regex değil (öğretmen girdisi; ReDoS yok).
    liquid_places: tuple[tuple[str, str], ...] = ()
    other_ids: frozenset[str] = frozenset()  # aynı tanımı kullanan kimlikler (destekli sürüm)

    def __post_init__(self) -> None:
        concept(self.misconception)
        missing = [
            name
            for stage, names in (
                (self.first, ("with_phrase", "at_phrase", "for_phrase")),
                (self.second, ("question_phrase", "hint_phrase")),
            )
            for name in names
            if not getattr(stage, name)
        ]
        if missing:
            raise ValueError(f"{self.scenario_id}: aşama ifadeleri eksik: {missing}")

    def concept(self, name: str) -> Concept:
        return concept(name)

    def holds(self, name: Literal["misconception"], text: str) -> bool:
        return concept(getattr(self, name))(text)

    def normalize_liquids(self, text: str) -> str:
        out = text
        for pattern, repl in _aliases_for(self.liquid_places):
            out = re.sub(pattern, repl, out, flags=re.IGNORECASE)
        return out


# "deniz suyundan" → "tuzlu sudan": tamlama ekleri yalın sıvı adının ekine çevrilir.
_COMPOUND_SUFFIXES = (
    ("suyundan", "sudan"),
    ("suyunda", "suda"),
    ("suyuna", "suya"),
    ("suyunun", "suyun"),
    ("suyunu", "suyu"),
    ("suyu", "su"),
    ("su", "su"),
)
_PLACE_SUFFIXES = (
    ("de", "suda"),
    ("da", "suda"),
    ("in", "suyun"),
    ("ün", "suyun"),
    ("e", "suya"),
    ("a", "suya"),
    ("den", "sudan"),
    ("dan", "sudan"),
    ("", "su"),
)


@functools.cache
def _aliases_for(places: tuple[tuple[str, str], ...]) -> tuple[tuple[str, str], ...]:
    return tuple(
        alias for place, adjective in places for alias in _liquid_aliases(place, adjective)
    )


def _liquid_aliases(place: str, adjective: str) -> tuple[tuple[str, str], ...]:
    """Yer adını ("deniz", "göl") sıvı adına ("tuzlu su", "tatlı su") ekleriyle çevirir."""
    compound = tuple(
        (rf"\b{re.escape(place)}\s+{form}\b", f"{adjective} {target}")
        for form, target in _COMPOUND_SUFFIXES
    )
    # "denizdeki su" = "tuzlu su", "göldeki" = "tatlı sudaki" (denetci-34)
    located = (
        (rf"\b{re.escape(place)}(?:de|da|te|ta)ki\s+su\b", f"{adjective} su"),
        (rf"\b{re.escape(place)}(?:de|da|te|ta)ki\b", f"{adjective} sudaki"),
    )
    bare = tuple(
        (rf"\b{re.escape(place)}{suffix}\b", f"{adjective} {target}")
        for suffix, target in _PLACE_SUFFIXES
    )
    return compound + located + bare
