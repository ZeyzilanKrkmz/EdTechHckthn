"""Canonical runtime contracts for Kiko MVP.

Owner: Zeynep (Backend & Integration). Other teams treat this file as read-only;
contract changes are requested via worklog (see AGENTS.md §5).

Locked field names come from AGENTS.md §6 and MUST NOT change during the MVP.
Every model is strict (`extra="forbid"`): unknown fields are rejected.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CONTRACT_VERSION = "2.0.0"

# --------------------------------------------------------------------------- #
# Base
# --------------------------------------------------------------------------- #


class StrictModel(BaseModel):
    """Base for every contract model: unknown fields rejected, enums serialised as values."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=False,
    )


# --------------------------------------------------------------------------- #
# Constrained scalar types
# --------------------------------------------------------------------------- #

Score = Annotated[int, Field(ge=0, le=100, description="Puan, 0..100")]
ConfidenceDelta = Annotated[int, Field(ge=0, le=50, description="Güven artışı, 0..50")]
Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(_[a-z0-9]+)*$", max_length=80)]
MisconceptionTag = Annotated[
    str,
    Field(
        pattern=r"^[a-z0-9]+(_[a-z0-9]+)*$",
        max_length=80,
        description="snake_case yanılgı etiketi; izinli liste KNOWN_MISCONCEPTIONS",
    ),
]
StudentId = Annotated[str, Field(pattern=r"^stu_[a-z0-9_]+$", max_length=64)]
ContentId = Annotated[str, Field(pattern=r"^cnt_[a-z0-9_]+$", max_length=64)]
EvidenceId = Annotated[str, Field(pattern=r"^ev_[a-z0-9_]+$", max_length=64)]
SessionId = Annotated[str, Field(pattern=r"^ses_[a-z0-9_]+$", max_length=64)]
HttpUrlStr = Annotated[str, Field(pattern=r"^https?://\S+$", max_length=2048)]


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #


class Topic(str, Enum):
    kati_basinci = "kati_basinci"
    sivi_basinci = "sivi_basinci"
    gaz_basinci = "gaz_basinci"


class MasteryStatus(str, Enum):
    """Konu durum makinesi. Baros harita bölgeleri bu değerden hesaplanır."""

    foggy = "foggy"  # henüz açılmamış / sisli
    needs_simulation = "needs_simulation"  # aktif yanılgı var, simülasyon gerekli
    in_progress = "in_progress"  # yanılgı kalktı, bağımsız skor henüz eşik altında
    mastered = "mastered"


class KikoMood(str, Enum):
    curious = "curious"
    thinking = "thinking"
    happy = "happy"
    concerned = "concerned"


class Zone(str, Enum):
    bataklik_gecidi = "bataklik_gecidi"
    derin_deniz_ussu = "derin_deniz_ussu"
    zirve_kampi = "zirve_kampi"


class ContentFormat(str, Enum):
    short_video = "short_video"
    interactive_sim = "interactive_sim"
    reading = "reading"
    quiz = "quiz"
    experiment = "experiment"


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class PerformanceType(str, Enum):
    assisted = "assisted"
    independent = "independent"


class TeacherFlag(str, Enum):
    """AI önerisi; öğretmen onayı olmadan kesin karar değildir."""

    ready_for_gaz_basinci = "ready_for_gaz_basinci"
    needs_more_practice = "needs_more_practice"
    needs_teacher_review = "needs_teacher_review"


class SimulationState(str, Enum):
    misconception_present = "misconception_present"
    depth_probe = "depth_probe"
    density_transfer = "density_transfer"
    ready_to_evaluate = "ready_to_evaluate"
    completed = "completed"


class ChatRole(str, Enum):
    student = "student"
    kiko = "kiko"


class SignalType(str, Enum):
    """Recommendation skor bileşenleri. Only measured data: no teacher-entered profile."""

    base = "base"  # +10 (topic hard filter passed)
    misconception_match = "misconception_match"  # +50 (targets an active misconception)
    difficulty_fit = "difficulty_fit"  # +25 (fits the independent-score level)
    active_format = "active_format"  # +15 (interactive_sim / experiment: see it, test it)


class ComponentHealth(str, Enum):
    ok = "ok"
    degraded = "degraded"
    unavailable = "unavailable"
    mock = "mock"


class ErrorCode(str, Enum):
    validation_error = "validation_error"
    not_found = "not_found"
    conflict = "conflict"
    ai_timeout = "ai_timeout"
    ai_invalid_output = "ai_invalid_output"
    ai_unavailable = "ai_unavailable"
    db_unavailable = "db_unavailable"
    evidence_rejected = "evidence_rejected"
    internal_error = "internal_error"


# Allow-list for evaluator `resolved_tag` (SEMRA-AI-04). Extend via worklog request.
KNOWN_MISCONCEPTIONS: frozenset[str] = frozenset(
    {
        "sivi_basinci_kap_sekline_baglidir",
        "sivi_basinci_sivi_miktarina_baglidir",
        "kati_basinci_sadece_agirliga_baglidir",
        "gaz_basinci_sadece_yukari_etki_eder",
    }
)

# Zone ↔ topic mapping used by the student map (ZILAN-GAM-02).
ZONE_TOPIC: dict[Zone, Topic] = {
    Zone.bataklik_gecidi: Topic.kati_basinci,
    Zone.derin_deniz_ussu: Topic.sivi_basinci,
    Zone.zirve_kampi: Topic.gaz_basinci,
}


# --------------------------------------------------------------------------- #
# Domain: StudentTwin
# --------------------------------------------------------------------------- #


class LearningProfile(StrictModel):
    """DEPRECATED, not part of the contract (removed 2026-11-28: teachers do not enter it).

    Kept only so app/repositories/postgres.py still imports during the transition.
    TODO(GIZEM-DB, contract v2): delete once repositories/seeds no longer use it.
    """

    preferred_formats: list[ContentFormat] = Field(max_length=5)
    attention_span_min: int = Field(ge=1, le=60)
    strengths: list[Slug] = Field(max_length=10)
    challenges: list[Slug] = Field(max_length=10)


def _drop_legacy(data: object, keys: tuple[str, ...]) -> object:
    """Transition only: silently drop fields removed in contract v2 (old seeds/DB rows).

    Every other unknown field is still rejected by extra="forbid".
    """
    if isinstance(data, dict) and any(k in data for k in keys):
        return {k: v for k, v in data.items() if k not in keys}
    return data


class TopicMastery(StrictModel):
    assisted_score: Score
    independent_score: Score
    status: MasteryStatus
    active_misconceptions: list[MisconceptionTag] = Field(max_length=10)


class KikoState(StrictModel):
    energy_level: Score
    current_zone: Zone
    mood: KikoMood


class StudentTwin(StrictModel):
    student_id: StudentId
    name: str = Field(min_length=1, max_length=80)
    grade: int = Field(ge=1, le=12)
    topic_mastery: dict[Topic, TopicMastery]
    kiko_state: KikoState

    _legacy = model_validator(mode="before")(
        classmethod(lambda cls, data: _drop_legacy(data, ("learning_profile",)))
    )


# --------------------------------------------------------------------------- #
# Domain: ContentTwin
# --------------------------------------------------------------------------- #


class ContentTwin(StrictModel):
    content_id: ContentId
    title: str = Field(min_length=1, max_length=200)
    source_platform: str = Field(min_length=1, max_length=80)
    url: HttpUrlStr
    topic: Topic
    target_misconception: MisconceptionTag | None
    format: ContentFormat
    difficulty: Difficulty
    why_template: str = Field(min_length=1, max_length=300)

    _legacy = model_validator(mode="before")(
        classmethod(lambda cls, data: _drop_legacy(data, ("duration_min",)))
    )


# --------------------------------------------------------------------------- #
# Domain: LearningEvidence
# --------------------------------------------------------------------------- #


class LearningEvidence(StrictModel):
    evidence_id: EvidenceId
    student_id: StudentId
    topic: Topic
    scenario_id: Slug
    performance_type: PerformanceType
    misconception_resolved: bool
    resolved_tag: MisconceptionTag | None
    confidence_delta: ConfidenceDelta
    student_quote: str = Field(min_length=1, max_length=500)
    ai_reasoning: str = Field(min_length=1, max_length=1000)
    teacher_flag: TeacherFlag

    @model_validator(mode="after")
    def _resolved_tag_consistent(self) -> LearningEvidence:
        if self.misconception_resolved and self.resolved_tag is None:
            raise ValueError("misconception_resolved=true requires resolved_tag")
        if not self.misconception_resolved and self.resolved_tag is not None:
            raise ValueError("resolved_tag must be null when misconception_resolved=false")
        return self


# --------------------------------------------------------------------------- #
# API: common
# --------------------------------------------------------------------------- #


class ErrorBody(StrictModel):
    code: ErrorCode
    message: str = Field(max_length=500)
    request_id: str = Field(max_length=64)
    details: list[dict[str, str]] | None = None


class ErrorResponse(StrictModel):
    error: ErrorBody


class HealthResponse(StrictModel):
    status: Literal["ok", "degraded"]
    contract_version: str
    components: dict[str, ComponentHealth]


# --------------------------------------------------------------------------- #
# API: recommendation
# --------------------------------------------------------------------------- #


class RecommendRequest(StrictModel):
    student_id: StudentId
    topic: Topic
    limit: int = Field(default=3, ge=1, le=10)


class MatchedSignal(StrictModel):
    signal: SignalType
    points: int = Field(ge=0, le=50)
    detail: str = Field(max_length=200)


class Recommendation(StrictModel):
    content: ContentTwin
    score: int = Field(ge=0, le=100)
    why: str = Field(min_length=1, max_length=400)
    matched_signals: list[MatchedSignal]


class RecommendResponse(StrictModel):
    student_id: StudentId
    topic: Topic
    recommendations: list[Recommendation]


# --------------------------------------------------------------------------- #
# API: simulation
# --------------------------------------------------------------------------- #


class ChatMessage(StrictModel):
    role: ChatRole
    text: str = Field(min_length=1, max_length=1000)


class SimulationChatRequest(StrictModel):
    student_id: StudentId
    scenario_id: Slug
    session_id: SessionId | None = Field(
        default=None, description="Boş gelirse yeni oturum açılır."
    )
    message: str = Field(min_length=1, max_length=1000)
    performance_type: PerformanceType = PerformanceType.assisted


class SimulationChatResponse(StrictModel):
    session_id: SessionId
    reply: ChatMessage
    state: SimulationState
    kiko_mood: KikoMood
    performance_type: PerformanceType
    turn_index: int = Field(ge=0)
    fallback_used: bool


class SimulationEvaluateRequest(StrictModel):
    student_id: StudentId
    session_id: SessionId


class SimulationEvaluateResponse(StrictModel):
    evidence: LearningEvidence
    twin: StudentTwin
    duplicate: bool = Field(description="Aynı session+transcript daha önce işlendiyse true.")
    fallback_used: bool


# --------------------------------------------------------------------------- #
# API: teacher dashboard
# --------------------------------------------------------------------------- #


class TeacherStudentCard(StrictModel):
    student_id: StudentId
    name: str = Field(min_length=1, max_length=80)
    grade: int = Field(ge=1, le=12)
    topic_mastery: dict[Topic, TopicMastery]
    evidences: list[LearningEvidence]


AI_DISCLAIMER = (
    "AI çıkarımları öneridir; kesin öğrenme kararı öğretmen incelemesinden sonra verilir."
)


class TeacherDashboardResponse(StrictModel):
    generated_at: datetime
    ai_disclaimer: str = AI_DISCLAIMER
    students: list[TeacherStudentCard]


# --------------------------------------------------------------------------- #
# API: demo reset
# --------------------------------------------------------------------------- #


class DemoResetResponse(StrictModel):
    status: Literal["reset"]
    student_id: StudentId
    independent_score: Score
    evidence_count: int = Field(ge=0)


# Models exported to JSON Schema / TypeScript (order = output order).
EXPORTED_MODELS: tuple[type[BaseModel], ...] = (
    StudentTwin,
    ContentTwin,
    LearningEvidence,
    ErrorResponse,
    HealthResponse,
    RecommendRequest,
    RecommendResponse,
    SimulationChatRequest,
    SimulationChatResponse,
    SimulationEvaluateRequest,
    SimulationEvaluateResponse,
    TeacherDashboardResponse,
    DemoResetResponse,
)
