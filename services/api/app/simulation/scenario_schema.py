"""Senaryo belgesi (JSON) şeması: öğretmenin ya da içerik ekibinin yazdığı görev (K-032, 4. iş).

Belge yalnız veri taşır: kavram denetleyicisi adları (`concepts.CONCEPTS`), metinler, düz kelime
listeleri. Kod, regex ya da biçim dizgisi kabul edilmez: öğretmen girdisinden regex derlenmez
(ReDoS yok), bilinmeyen alan reddedilir (`extra="forbid"`), uzunluklar sınırlıdır.

Şema biçim doğrulamasıdır. Kiko metinlerinin içerik denetimi (her repliğin Kiko denetiminden
geçmesi, eksik metinler) `app.ai.scenario_review.review_scenario` ile yapılır; yayına almadan önce
ikisi de geçmelidir.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.ai.kiko_prompt import ReplyIntent
from app.models import KNOWN_MISCONCEPTIONS, Topic
from app.simulation.concepts import CONCEPTS
from app.simulation.scenario_model import ScenarioSpec, StageSpec

SCHEMA_VERSION = 1
MAX_DOCUMENT_BYTES = 64_000

ConceptName = Annotated[str, Field(min_length=1, max_length=64)]
# Türkçe küçük harfli tek kelime: konu kelimeleri ve yer/sıvı adları (regex değil).
Word = Annotated[str, Field(pattern=r"^[a-zçğıöşüâîû]{1,30}$")]
Phrase = Annotated[str, Field(max_length=80)]
ScenarioId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{2,63}$")]
ReplyText = Annotated[str, Field(min_length=1, max_length=600)]
NextStepKey = Literal["independent", "depth_support", "density_support", "no_depth", "no_density"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)


class StageDocument(_Strict):
    explains: ConceptName
    partial: ConceptName = "never"
    predicts: ConceptName = "never"
    mentions: ConceptName = "never"
    restates: ConceptName = "never"
    blockers: list[ConceptName] = Field(default_factory=list, max_length=4)
    leak: ConceptName = "never"
    conclusion: ConceptName = "never"
    strict_leak: ConceptName = "never"
    title: Annotated[str, Field(min_length=1, max_length=40)]
    with_phrase: Phrase = ""
    at_phrase: Phrase = ""
    for_phrase: Phrase = ""
    question_phrase: Phrase = ""
    hint_phrase: Phrase = ""

    @field_validator(
        "explains",
        "partial",
        "predicts",
        "mentions",
        "restates",
        "leak",
        "conclusion",
        "strict_leak",
    )
    @classmethod
    def _known_concept(cls, name: str) -> str:
        if name not in CONCEPTS:
            raise ValueError(f"bilinmeyen kavram denetleyicisi: {name}")
        return name

    @field_validator("blockers")
    @classmethod
    def _known_blockers(cls, names: list[str]) -> list[str]:
        for name in names:
            cls._known_concept(name)
        return names


class ScenarioDocument(_Strict):
    schema_version: Literal[1] = 1
    scenario_id: ScenarioId
    other_ids: list[ScenarioId] = Field(default_factory=list, max_length=4)
    title: Annotated[str, Field(min_length=1, max_length=80)]
    topic: Topic
    target_misconception: str
    setting: Annotated[str, Field(min_length=1, max_length=400)]
    first: StageDocument
    second: StageDocument
    misconception: ConceptName
    guard_profile: Literal["tank", "diver", "concepts"] = "tank"
    suggests_gas_next: bool = False
    required_topics: dict[ReplyIntent, list[Word]] = Field(default_factory=dict)
    goals: dict[ReplyIntent, Annotated[str, Field(min_length=1, max_length=1200)]] = Field(
        default_factory=dict
    )
    replies: dict[ReplyIntent, Annotated[list[ReplyText], Field(min_length=1, max_length=5)]] = (
        Field(default_factory=dict)
    )
    next_steps: dict[NextStepKey, Annotated[str, Field(min_length=1, max_length=400)]] = Field(
        default_factory=dict
    )
    liquid_places: list[tuple[Word, Word]] = Field(default_factory=list, max_length=8)

    @field_validator("target_misconception")
    @classmethod
    def _known_misconception(cls, tag: str) -> str:
        if tag not in KNOWN_MISCONCEPTIONS:
            raise ValueError(f"KNOWN_MISCONCEPTIONS dışında yanılgı etiketi: {tag}")
        return tag

    @field_validator("misconception")
    @classmethod
    def _known_misconception_concept(cls, name: str) -> str:
        return StageDocument._known_concept(name)

    @model_validator(mode="after")
    def _consistent(self) -> ScenarioDocument:
        # Yanılgı etiketi konunun önekiyle başlar: kati_basinci_… yalnız katı görevde (denetci-33).
        if not self.target_misconception.startswith(f"{self.topic.value}_"):
            raise ValueError("yanılgı etiketi görevin konusuyla uyuşmuyor")
        if self.scenario_id in self.other_ids or len(set(self.other_ids)) != len(self.other_ids):
            raise ValueError("other_ids kendi kimliğini ya da yinelenen kimlik içeremez")
        return self

    def to_spec(self) -> ScenarioSpec:
        """Motorun okuduğu değişmez biçim. Aşama ifadeleri eksikse `ValueError`."""
        return ScenarioSpec(
            scenario_id=self.scenario_id,
            other_ids=frozenset(self.other_ids),
            title=self.title,
            topic=self.topic,
            target_misconception=self.target_misconception,
            setting=self.setting,
            first=_stage_spec(self.first),
            second=_stage_spec(self.second),
            misconception=self.misconception,
            guard_profile=self.guard_profile,
            suggests_gas_next=self.suggests_gas_next,
            required_topics=MappingProxyType(
                {intent: tuple(words) for intent, words in self.required_topics.items()}
            ),
            goals=MappingProxyType(dict(self.goals)),
            replies=MappingProxyType(
                {intent: tuple(texts) for intent, texts in self.replies.items()}
            ),
            next_steps=MappingProxyType({str(k): v for k, v in self.next_steps.items()}),
            liquid_places=tuple((place, liquid) for place, liquid in self.liquid_places),
        )

    @classmethod
    def from_spec(cls, spec: ScenarioSpec) -> ScenarioDocument:
        return cls.model_validate(
            {
                "scenario_id": spec.scenario_id,
                "other_ids": sorted(spec.other_ids),
                "title": spec.title,
                "topic": spec.topic,
                "target_misconception": spec.target_misconception,
                "setting": spec.setting,
                "first": _stage_dict(spec.first),
                "second": _stage_dict(spec.second),
                "misconception": spec.misconception,
                "guard_profile": spec.guard_profile,
                "suggests_gas_next": spec.suggests_gas_next,
                "required_topics": {k: list(v) for k, v in spec.required_topics.items()},
                "goals": dict(spec.goals),
                "replies": {k: list(v) for k, v in spec.replies.items()},
                "next_steps": dict(spec.next_steps),
                "liquid_places": [list(pair) for pair in spec.liquid_places],
            }
        )


_STAGE_FIELDS = (
    "explains",
    "partial",
    "predicts",
    "mentions",
    "restates",
    "leak",
    "conclusion",
    "strict_leak",
    "title",
    "with_phrase",
    "at_phrase",
    "for_phrase",
    "question_phrase",
    "hint_phrase",
)


def _stage_spec(doc: StageDocument) -> StageSpec:
    return StageSpec(
        blockers=tuple(doc.blockers), **{name: getattr(doc, name) for name in _STAGE_FIELDS}
    )


def _stage_dict(stage: StageSpec) -> dict[str, object]:
    return {"blockers": list(stage.blockers)} | {
        name: getattr(stage, name) for name in _STAGE_FIELDS
    }


def parse_document(raw: str | bytes) -> ScenarioDocument:
    """JSON metninden belge; boyut sınırı aşılırsa ya da şema tutmazsa `ValueError`."""
    size = len(raw.encode() if isinstance(raw, str) else raw)
    if size > MAX_DOCUMENT_BYTES:
        raise ValueError(f"senaryo belgesi çok büyük ({size} > {MAX_DOCUMENT_BYTES} bayt)")
    return ScenarioDocument.model_validate_json(raw)


def load_document(path: Path) -> ScenarioDocument:
    return parse_document(path.read_bytes())


def dump_document(doc: ScenarioDocument) -> str:
    """Kararlı, okunur JSON (Türkçe karakterler olduğu gibi)."""
    data = doc.model_dump(mode="json")
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"
