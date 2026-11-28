"""Memory ve PostgreSQL repository'lerinin ortak yazma kuralları (GIZEM-DB-04)."""

from app.models import LearningEvidence, PerformanceType, StudentTwin, TopicMastery
from app.orchestration.ports import StaleTwinError
from app.repositories import errors


def checked_mastery(
    current: TopicMastery | None, updated_twin: StudentTwin, evidence: LearningEvidence
) -> TopicMastery:
    """Backend'in hesapladığı skorun güncel kayda dayandığını doğrular.

    Twin transaction dışında okunduğu için, arada başka bir evidence yazıldıysa
    hesap eskimiştir: `StaleTwinError` fırlatılır, backend yeniden okuyup dener.
    """
    new = updated_twin.topic_mastery.get(evidence.topic)
    if current is None or new is None:
        raise errors.conflict("Öğrencide bu konu için kayıt yok.")

    independent = evidence.performance_type is PerformanceType.independent
    delta = evidence.confidence_delta
    expected = (
        min(100, current.assisted_score + (0 if independent else delta)),
        min(100, current.independent_score + (delta if independent else 0)),
    )
    removed = set(current.active_misconceptions) - set(new.active_misconceptions)
    added = set(new.active_misconceptions) - set(current.active_misconceptions)
    removable = {evidence.resolved_tag} if independent else set()
    if (new.assisted_score, new.independent_score) != expected or added or removed - removable:
        raise StaleTwinError
    return new
