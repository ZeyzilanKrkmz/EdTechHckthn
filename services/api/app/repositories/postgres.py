"""PostgreSQL repository'leri (GIZEM-DB-02). Port tanımları: app/orchestration/ports.py."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import Engine, create_engine, delete, func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.db import seed, tables
from app.db.config import database_url
from app.models import (
    ChatMessage,
    ComponentHealth,
    ContentTwin,
    KikoState,
    LearningEvidence,
    LearningProfile,
    PerformanceType,
    SimulationState,
    StudentTwin,
    Topic,
    TopicMastery,
)
from app.orchestration.ports import SimulationSession
from app.repositories import errors
from app.repositories.rules import checked_mastery


def make_engine(url: URL | str | None = None) -> Engine:
    # hide_parameters: öğrenci metni hata mesajı ve loglara düşmesin.
    return create_engine(
        url or database_url(),
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )


@contextmanager
def _transaction(engine: Engine) -> Iterator[Session]:
    """Tek transaction; hata olursa tümü geri alınır."""
    try:
        with Session(engine) as session, session.begin():
            yield session
    except IntegrityError:
        # `from None`: PostgreSQL hata detayı satır içeriğini taşıyabilir.
        raise errors.conflict() from None
    except OperationalError:
        raise errors.unavailable() from None


def _twin(row: tables.StudentTwin, mastery: list[tables.TopicMastery]) -> StudentTwin:
    return StudentTwin(
        student_id=row.student_id,
        name=row.name,
        grade=row.grade,
        learning_profile=LearningProfile(
            preferred_formats=row.preferred_formats,
            attention_span_min=row.attention_span_min,
            strengths=row.strengths,
            challenges=row.challenges,
        ),
        topic_mastery={
            m.topic: TopicMastery(
                assisted_score=m.assisted_score,
                independent_score=m.independent_score,
                status=m.status,
                active_misconceptions=m.active_misconceptions,
            )
            for m in mastery
        },
        kiko_state=KikoState(
            energy_level=row.energy_level, current_zone=row.current_zone, mood=row.mood
        ),
    )


def _from_row(model, row):
    """Satırdan yalnız kontratta bulunan alanları alır."""
    return model.model_validate({name: getattr(row, name) for name in model.model_fields})


class PostgresStudentTwinRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get(self, student_id: str) -> StudentTwin | None:
        found = self._load(tables.StudentTwin.student_id == student_id)
        return found[0] if found else None

    def list_all(self) -> list[StudentTwin]:
        return self._load()

    def _load(self, *where) -> list[StudentTwin]:
        # Tek sorgu: twin ve skorlar aynı anlık görüntüden okunur.
        query = (
            select(tables.StudentTwin, tables.TopicMastery)
            .outerjoin(
                tables.TopicMastery,
                tables.TopicMastery.student_id == tables.StudentTwin.student_id,
            )
            .where(*where)
            .order_by(tables.StudentTwin.student_id, tables.TopicMastery.topic)
        )
        with _transaction(self._engine) as db:
            grouped: dict[str, tuple[tables.StudentTwin, list[tables.TopicMastery]]] = {}
            for student, mastery in db.execute(query):
                entry = grouped.setdefault(student.student_id, (student, []))
                if mastery is not None:
                    entry[1].append(mastery)
            return [_twin(student, mastery) for student, mastery in grouped.values()]


class PostgresContentTwinRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_by_topic(self, topic: Topic) -> list[ContentTwin]:
        query = (
            select(tables.ContentTwin)
            .where(tables.ContentTwin.topic == topic.value)
            .order_by(tables.ContentTwin.content_id)
        )
        with _transaction(self._engine) as db:
            return [_from_row(ContentTwin, row) for row in db.scalars(query)]


class PostgresLearningEvidenceRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def list_for_student(self, student_id: str) -> list[LearningEvidence]:
        table = tables.LearningEvidence
        query = (
            select(table)
            .where(table.student_id == student_id)
            .order_by(table.created_at, table.evidence_id)
        )
        with _transaction(self._engine) as db:
            return [_from_row(LearningEvidence, row) for row in db.scalars(query)]

    def get_for_session(self, session_id: str) -> LearningEvidence | None:
        table = tables.LearningEvidence
        query = (
            select(table)
            .where(table.session_id == session_id)
            .order_by(table.created_at.desc(), table.evidence_id)
            .limit(1)
        )
        with _transaction(self._engine) as db:
            row = db.scalars(query).first()
            return _from_row(LearningEvidence, row) if row else None

    def record_with_twin(
        self,
        session_id: str,
        transcript_hash: str,
        evidence: LearningEvidence,
        updated_twin: StudentTwin,
    ) -> bool:
        if evidence.student_id != updated_twin.student_id:
            raise errors.conflict("Evidence ve twin farklı öğrencilere ait.")
        with _transaction(self._engine) as db:
            # Aynı öğrencinin yazımları sıraya girer.
            _lock_student(db, evidence.student_id)
            inserted = db.execute(
                insert(tables.LearningEvidence)
                .values(
                    session_id=session_id,
                    transcript_hash=transcript_hash,
                    **evidence.model_dump(mode="json"),
                )
                .on_conflict_do_nothing(index_elements=["session_id", "transcript_hash"])
                .returning(tables.LearningEvidence.evidence_id)
            ).first()
            if inserted is None:
                return False
            row = db.get(tables.TopicMastery, (evidence.student_id, evidence.topic.value))
            current = _from_row(TopicMastery, row) if row else None
            mastery = checked_mastery(current, updated_twin, evidence)
            _save_twin(db, updated_twin, evidence.topic, mastery)
            return True


def _lock_student(db: Session, student_id: str) -> None:
    query = (
        select(tables.StudentTwin.student_id)
        .where(tables.StudentTwin.student_id == student_id)
        .with_for_update()
    )
    if db.execute(query).first() is None:
        raise errors.twin_missing()


def _save_twin(db: Session, twin: StudentTwin, topic: Topic, mastery: TopicMastery) -> None:
    """Yalnız evidence'ın etkilediği alanları yazar: Kiko durumu ve ilgili konu."""
    db.execute(
        update(tables.StudentTwin)
        .where(tables.StudentTwin.student_id == twin.student_id)
        .values(**twin.kiko_state.model_dump(mode="json"), updated_at=func.now())
    )
    db.execute(
        update(tables.TopicMastery)
        .where(
            tables.TopicMastery.student_id == twin.student_id,
            tables.TopicMastery.topic == topic.value,
        )
        .values(**mastery.model_dump(mode="json"), updated_at=func.now())
    )


class PostgresSimulationSessionRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def create(self, session: SimulationSession) -> None:
        with _transaction(self._engine) as db:
            db.add(
                tables.SimulationSession(
                    session_id=session.session_id,
                    student_id=session.student_id,
                    scenario_id=session.scenario_id,
                    topic=session.topic.value,
                    performance_type=session.performance_type.value,
                    state=session.state.value,
                    transcript=[m.model_dump(mode="json") for m in session.transcript],
                )
            )

    def get(self, session_id: str) -> SimulationSession | None:
        with _transaction(self._engine) as db:
            row = db.get(tables.SimulationSession, session_id)
            if row is None:
                return None
            return SimulationSession(
                session_id=row.session_id,
                student_id=row.student_id,
                scenario_id=row.scenario_id,
                topic=Topic(row.topic),
                performance_type=PerformanceType(row.performance_type),
                state=SimulationState(row.state),
                transcript=[ChatMessage.model_validate(m) for m in row.transcript],
            )

    def save(self, session: SimulationSession) -> None:
        """Yalnız state ve transcript değişir. Başka yazarın mesajını ezen kayıt reddedilir."""
        transcript = [m.model_dump(mode="json") for m in session.transcript]
        with _transaction(self._engine) as db:
            row = db.get(tables.SimulationSession, session.session_id, with_for_update=True)
            if row is None:
                raise errors.session_missing()
            if transcript[: len(row.transcript)] != row.transcript:
                raise errors.conflict("Oturum başka bir istekle güncellendi.")
            row.state = session.state.value
            row.transcript = transcript
            row.updated_at = func.now()


class PostgresDemoResetService:
    """Öğrenciyi ve içerikleri seed haline döndürür (GIZEM-DB-05). Tek transaction."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def reset(self, student_id: str) -> None:
        twin = next((t for t in seed.load_students() if t.student_id == student_id), None)
        # Seed'i olmayan öğrencinin verisi silinmez.
        if twin is None:
            raise errors.twin_missing()
        contents = seed.load_contents()
        with _transaction(self._engine) as db:
            _lock_student(db, student_id)
            for table in (tables.LearningEvidence, tables.SimulationSession, tables.TopicMastery):
                db.execute(delete(table).where(table.student_id == student_id))
            db.execute(
                update(tables.StudentTwin)
                .where(tables.StudentTwin.student_id == student_id)
                .values(**seed.student_columns(twin), updated_at=func.now())
            )
            seed.insert_mastery(db, twin)
            seed.write_contents(db, contents)


class PostgresHealthProbe:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def health(self) -> ComponentHealth:
        try:
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:  # health asla hata fırlatmaz
            return ComponentHealth.unavailable
        return ComponentHealth.ok


@dataclass(frozen=True)
class PostgresRepositories:
    twins: PostgresStudentTwinRepository
    contents: PostgresContentTwinRepository
    evidence: PostgresLearningEvidenceRepository
    sessions: PostgresSimulationSessionRepository
    db_health: PostgresHealthProbe
    demo_reset: PostgresDemoResetService


def postgres_repositories(engine: Engine | None = None) -> PostgresRepositories:
    engine = engine or make_engine()
    return PostgresRepositories(
        twins=PostgresStudentTwinRepository(engine),
        contents=PostgresContentTwinRepository(engine),
        evidence=PostgresLearningEvidenceRepository(engine),
        sessions=PostgresSimulationSessionRepository(engine),
        db_health=PostgresHealthProbe(engine),
        demo_reset=PostgresDemoResetService(engine),
    )
