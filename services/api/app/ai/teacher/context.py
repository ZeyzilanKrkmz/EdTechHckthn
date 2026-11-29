"""Öğretmen paneli servislerinin girdi ve çıktı modelleri.

Girdi kontrattaki tiplerden oluşur (`StudentTwin`, `LearningEvidence`, `SimulationSession`);
kontrat değişmez. Çıktılar bu pakete özgüdür; uç açılınca Zeynep kontrata taşır (Z-2).
Kanıtların sırası kronolojik varsayılır: aynı öğrencinin son kanıtı listede en sondakidir.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.models import (
    ClassOutcomesResponse,
    LearningEvidence,
    StudentOutcomesResponse,
    StudentTwin,
    Topic,
)
from app.orchestration.ports import SimulationSession


@dataclass(frozen=True)
class ClassContext:
    """Bir sınıfın öğretmen paneli için gereken verisi (backend getirir)."""

    class_id: str
    class_name: str
    is_sample: bool  # sentetik demo sınıfı: ekranda "örnek veri" etiketi (K-021 ilke 8)
    twins: list[StudentTwin]
    evidences: list[LearningEvidence]
    sessions: list[SimulationSession] = field(default_factory=list)
    topic: Topic = Topic.sivi_basinci
    # OYSS (MEB ortak sınav) kazanım sonuçları, varsa (PR #13). Kiko skorunu değiştirmez;
    # asistan için ayrı olgulardır (Zeynep, PR #11 notu).
    class_outcomes: ClassOutcomesResponse | None = None
    student_outcomes: dict[str, StudentOutcomesResponse] = field(default_factory=dict)


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GroupKey(StrEnum):
    independent = "independent"  # yanılgı çözüldü, ipucusuz
    supported = "supported"  # yanılgı çözüldü, destekle
    not_resolved = "not_resolved"  # kanıt var, yanılgı sürüyor ya da kanıt yetersiz
    no_evidence = "no_evidence"  # henüz kanıt yok


class Share(_Out):
    """Pay ve payda ayrı: ekranda "5/24" yazılır, oran yalnız renk için."""

    count: int = Field(ge=0)
    total: int = Field(ge=0)


class MisconceptionShare(_Out):
    topic: Topic
    tag: str
    share: Share


class StudentGroup(_Out):
    key: GroupKey
    label: str
    student_ids: list[str]


class StageDifficulty(_Out):
    stage: str  # "depth" | "density"
    label: str
    supported: Share  # bu aşamada destek alan öğrenci / oturumu olan öğrenci
    student_ids: list[str] = Field(default_factory=list)  # destek alanlar


class ClassNextStep(_Out):
    text: str
    student_ids: list[str]
    basis: str  # hangi sayımdan geldiği (öğretmen ve denetim için)


class ClassOverview(_Out):
    class_id: str
    class_name: str
    is_sample: bool
    topic: Topic
    students: int = Field(ge=0)
    with_evidence: Share
    misconceptions: list[MisconceptionShare]
    groups: list[StudentGroup]
    stages: list[StageDifficulty]
    review_queue: list[str]  # öğretmen incelemesi önerilen kanıt kimlikleri, eskiden yeniye
    next_steps: list[ClassNextStep] = Field(max_length=3)


class StageSummary(_Out):
    stage: str
    label: str
    reached_at_answer: int | None  # kaçıncı öğrenci cevabında geçildi; geçilmediyse None
    support: list[str]  # bu aşamada Kiko'nun verdiği destek, olgu olarak
    quote: str | None  # aşamayı geçiren öğrenci cümlesi, birebir


class SessionSummary(_Out):
    session_id: str
    student_id: str
    student_answers: int
    stages: list[StageSummary]
    text: str  # şablon özet; öğrenci cümleleri yalnız `stages[].quote` içinde, birebir


class StudentTimeline(_Out):
    student_id: str
    name: str
    evidence_ids: list[str]  # eskiden yeniye
    confidence: str  # "1 kanıt, ipucusuz" gibi düz cümle; yüzde ya da yıldız yok
    active_misconceptions: list[str]
