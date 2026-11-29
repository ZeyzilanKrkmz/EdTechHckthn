"""SQLAlchemy tablo tanımları. API kontratı (Pydantic) app/models.py içindedir."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    Numeric,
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
EXAM_SITTINGS = ("asil", "mazeret")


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


class SchoolClass(Base):
    __tablename__ = "classes"
    __table_args__ = (*_not_blank("class_id", "name"), _between("grade", 1, 12))

    class_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    grade: Mapped[int] = mapped_column(SmallInteger)


class StudentTwin(Base):
    __tablename__ = "student_twins"
    __table_args__ = (
        *_not_blank("student_id", "name"),
        _one_of("current_zone", ZONES),
        _between("grade", 1, 12),
        _between("energy_level", 0, 100),
        _one_of("mood", KIKO_MOODS),
        *_not_blank("full_name", "full_name_key"),
        CheckConstraint("(full_name IS NULL) = (full_name_key IS NULL)", name="full_name_with_key"),
        UniqueConstraint("class_id", "full_name_key"),
    )

    student_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    grade: Mapped[int] = mapped_column(SmallInteger)
    energy_level: Mapped[int] = mapped_column(SmallInteger)
    current_zone: Mapped[str]
    mood: Mapped[str]
    updated_at: Mapped[datetime] = _timestamp()
    # Yalnız veritabanında: kontrattaki StudentTwin değişmez.
    class_id: Mapped[str | None] = mapped_column(ForeignKey("classes.class_id"))
    full_name: Mapped[str | None]
    full_name_key: Mapped[str | None]
    is_sample: Mapped[bool] = mapped_column(server_default=text("false"))
    added_in_app: Mapped[bool] = mapped_column(server_default=text("false"))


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
    difficulty: Mapped[str]
    why_template: Mapped[str]
    url_verified_on: Mapped[date | None]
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


class Exam(Base):
    __tablename__ = "exams"
    __table_args__ = (
        *_not_blank("exam_id", "course", "exam_name"),
        CheckConstraint("academic_year ~ '^[0-9]{4}-[0-9]{4}$'", name="academic_year_format"),
        _between("grade", 1, 12),
        UniqueConstraint("class_id", "academic_year", "course", "exam_name"),
    )

    exam_id: Mapped[str] = mapped_column(primary_key=True)
    class_id: Mapped[str] = mapped_column(ForeignKey("classes.class_id"))
    academic_year: Mapped[str]
    course: Mapped[str]
    exam_name: Mapped[str]
    grade: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = _timestamp()


class ExamImport(Base):
    __tablename__ = "exam_imports"
    __table_args__ = (
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256_format"),
        _one_of("sitting", EXAM_SITTINGS),
        *_not_blank("file_name"),
        # Bir öğrencinin bir sınavda tek sonucu olur (Asıl ya da Mazeret).
        UniqueConstraint("student_id", "exam_id"),
        Index(None, "exam_id"),
    )

    sha256: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_id: Mapped[str] = mapped_column(ForeignKey("exams.exam_id", ondelete="CASCADE"))
    student_id: Mapped[str] = mapped_column(
        ForeignKey("student_twins.student_id", ondelete="CASCADE")
    )
    file_name: Mapped[str]
    sitting: Mapped[str]
    created_at: Mapped[datetime] = _timestamp()


class ExamQuestionResult(Base):
    __tablename__ = "exam_question_results"
    __table_args__ = (
        CheckConstraint("question_no > 0", name="question_no_positive"),
        *_not_blank("outcome"),
        # Üst sınır NaN'ı da reddeder (PostgreSQL'de NaN her sayıdan büyük sayılır).
        CheckConstraint("max_score > 0 AND max_score <= 1000", name="max_score_range"),
        CheckConstraint("score >= 0 AND score <= max_score", name="score_range"),
        ForeignKeyConstraint(
            ["student_id", "exam_id"],
            ["exam_imports.student_id", "exam_imports.exam_id"],
            ondelete="CASCADE",
        ),
    )

    student_id: Mapped[str] = mapped_column(primary_key=True)
    exam_id: Mapped[str] = mapped_column(primary_key=True)
    question_no: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    outcome: Mapped[str]
    max_score: Mapped[Decimal] = mapped_column(Numeric)
    score: Mapped[Decimal] = mapped_column(Numeric)


class OutcomeTopic(Base):
    __tablename__ = "outcome_topic_map"
    __table_args__ = (*_not_blank("outcome_key", "outcome"), _one_of("topic", TOPICS))

    outcome_key: Mapped[str] = mapped_column(primary_key=True)
    outcome: Mapped[str]
    topic: Mapped[str]
