"""SQLAlchemy tablo tanımları. API kontratı (Pydantic) app/models.py içindedir."""

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TIMESTAMP
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# İzinli değerler app/models.py enum'larıyla aynı olmalıdır (sahibi: Zeynep).
TOPICS = ("kati_basinci", "sivi_basinci", "gaz_basinci")
ZONES = ("bataklik_gecidi", "derin_deniz_ussu", "zirve_kampi")
CONTENT_FORMATS = ("short_video", "interactive_sim", "reading", "quiz", "experiment")
TEACHER_FLAGS = ("ready_for_gaz_basinci", "needs_more_practice", "needs_teacher_review")
MASTERY_STATUSES = ("foggy", "needs_simulation", "in_progress", "mastered")
KIKO_MOODS = ("curious", "thinking", "happy", "concerned")
DIFFICULTIES = ("easy", "medium", "hard")
SIMULATION_STATES = (
    "misconception_present",
    "depth_probe",
    "density_transfer",
    "ready_to_evaluate",
    "completed",
)
PERFORMANCE_TYPES = ("assisted", "independent")


def _quoted(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


def _one_of(column: str, values: tuple[str, ...]) -> CheckConstraint:
    return CheckConstraint(f"{column} IN ({_quoted(values)})", name=f"{column}_allowed")


def _between(column: str, low: int, high: int) -> CheckConstraint:
    return CheckConstraint(f"{column} BETWEEN {low} AND {high}", name=f"{column}_range")


def _not_blank(*columns: str) -> list[CheckConstraint]:
    return [CheckConstraint(f"btrim({c}) <> ''", name=f"{c}_not_blank") for c in columns]


def _text_list() -> Mapped[list[str]]:
    return mapped_column(ARRAY(Text), server_default=text("'{}'"))


def _timestamp() -> Mapped[datetime]:
    return mapped_column(TIMESTAMP(timezone=True), server_default=func.now())


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
        }
    )
    type_annotation_map = {str: Text}


class StudentTwin(Base):
    __tablename__ = "student_twins"
    __table_args__ = (
        *_not_blank("student_id", "name"),
        _one_of("current_zone", ZONES),
        CheckConstraint(
            f"preferred_formats <@ ARRAY[{_quoted(CONTENT_FORMATS)}]::text[]",
            name="preferred_formats_allowed",
        ),
        _between("grade", 1, 12),
        CheckConstraint("attention_span_min > 0", name="attention_span_min_positive"),
        _between("energy_level", 0, 100),
        _one_of("mood", KIKO_MOODS),
    )

    student_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    grade: Mapped[int] = mapped_column(SmallInteger)
    preferred_formats: Mapped[list[str]] = _text_list()
    attention_span_min: Mapped[int] = mapped_column(SmallInteger)
    strengths: Mapped[list[str]] = _text_list()
    challenges: Mapped[list[str]] = _text_list()
    energy_level: Mapped[int] = mapped_column(SmallInteger)
    current_zone: Mapped[str]
    mood: Mapped[str]
    updated_at: Mapped[datetime] = _timestamp()


class TopicMastery(Base):
    __tablename__ = "topic_mastery"
    __table_args__ = (
        _one_of("topic", TOPICS),
        _between("assisted_score", 0, 100),
        _between("independent_score", 0, 100),
        _one_of("status", MASTERY_STATUSES),
    )

    student_id: Mapped[str] = mapped_column(
        ForeignKey("student_twins.student_id", ondelete="CASCADE"), primary_key=True
    )
    topic: Mapped[str] = mapped_column(primary_key=True)
    assisted_score: Mapped[int] = mapped_column(SmallInteger)
    independent_score: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str]
    active_misconceptions: Mapped[list[str]] = _text_list()
    updated_at: Mapped[datetime] = _timestamp()


class ContentTwin(Base):
    __tablename__ = "content_twins"
    __table_args__ = (
        *_not_blank("content_id", "title", "source_platform",
                    "target_misconception", "why_template"),
        _one_of("topic", TOPICS),
        _one_of("format", CONTENT_FORMATS),
        CheckConstraint("url ~ '^https?://[^[:space:]]+$'", name="url_http"),
        CheckConstraint("duration_min > 0", name="duration_min_positive"),
        _one_of("difficulty", DIFFICULTIES),
        Index(None, "topic", "target_misconception"),
    )

    content_id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    source_platform: Mapped[str]
    url: Mapped[str]
    topic: Mapped[str]
    target_misconception: Mapped[str | None]
    format: Mapped[str]
    duration_min: Mapped[int] = mapped_column(SmallInteger)
    difficulty: Mapped[str]
    why_template: Mapped[str]
    url_verified_on: Mapped[date | None]
    duration_verified: Mapped[bool] = mapped_column(server_default=text("false"))
    needs_human_review: Mapped[bool] = mapped_column(server_default=text("true"))


class SimulationSession(Base):
    __tablename__ = "simulation_sessions"
    __table_args__ = (
        *_not_blank("session_id", "scenario_id"),
        _one_of("topic", TOPICS),
        _one_of("performance_type", PERFORMANCE_TYPES),
        _one_of("state", SIMULATION_STATES),
        CheckConstraint("jsonb_typeof(transcript) = 'array'", name="transcript_array"),
        # learning_evidences'in (session_id, student_id) FK hedefi.
        UniqueConstraint("session_id", "student_id"),
        Index(None, "student_id"),
    )

    session_id: Mapped[str] = mapped_column(primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("student_twins.student_id"))
    topic: Mapped[str]
    scenario_id: Mapped[str]
    performance_type: Mapped[str]
    state: Mapped[str] = mapped_column(server_default=text("'misconception_present'"))
    # ChatMessage listesi. Öğrenci metni içerir: loglanmaz.
    transcript: Mapped[list[dict]] = mapped_column(JSONB, server_default=text("'[]'"))
    created_at: Mapped[datetime] = _timestamp()
    updated_at: Mapped[datetime] = _timestamp()


class LearningEvidence(Base):
    __tablename__ = "learning_evidences"
    __table_args__ = (
        *_not_blank("evidence_id", "scenario_id", "student_quote", "ai_reasoning"),
        _one_of("topic", TOPICS),
        _one_of("teacher_flag", TEACHER_FLAGS),
        _one_of("performance_type", PERFORMANCE_TYPES),
        _between("confidence_delta", 0, 50),
        CheckConstraint(
            "misconception_resolved = (resolved_tag IS NOT NULL)",
            name="resolved_tag_consistent",
        ),
        CheckConstraint("transcript_hash ~ '^[0-9a-f]{64}$'", name="transcript_hash_sha256"),
        # Evidence, başka bir öğrencinin oturumuna bağlanamaz.
        ForeignKeyConstraint(
            ["session_id", "student_id"],
            ["simulation_sessions.session_id", "simulation_sessions.student_id"],
        ),
        UniqueConstraint("session_id", "transcript_hash"),
        Index(None, "student_id", "created_at"),
    )

    evidence_id: Mapped[str] = mapped_column(primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("student_twins.student_id"))
    session_id: Mapped[str]
    transcript_hash: Mapped[str] = mapped_column(String(64))
    topic: Mapped[str]
    scenario_id: Mapped[str]
    performance_type: Mapped[str]
    misconception_resolved: Mapped[bool]
    resolved_tag: Mapped[str | None]
    confidence_delta: Mapped[int] = mapped_column(SmallInteger)
    student_quote: Mapped[str]
    ai_reasoning: Mapped[str]
    teacher_flag: Mapped[str]
    created_at: Mapped[datetime] = _timestamp()
