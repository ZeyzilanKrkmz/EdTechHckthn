"""In-memory fakes for data and AI ports (ZEYNEP-BE-02).

These exist only so the API runs before GIZEM-DB-* and SEMRA-AI-* land.
They are NOT the real state machine or evaluator; they are deliberately simple
and deterministic. Replace them in `app/dependencies.py`, not here.
"""

from __future__ import annotations

import copy
import json
import os
import threading
from pathlib import Path

from app.models import (
    ComponentHealth,
    ContentTwin,
    KikoMood,
    LearningEvidence,
    PerformanceType,
    SimulationState,
    StudentTwin,
    TeacherFlag,
    Topic,
)
from app.orchestration.ports import EvaluationResult, KikoTurn, SimulationSession

_DEFAULT_FIXTURES = Path(__file__).resolve().parents[4] / "packages" / "contracts" / "fixtures"


def fixtures_dir() -> Path:
    return Path(os.environ.get("KIKO_FIXTURES_DIR", _DEFAULT_FIXTURES))


def _load(name: str) -> dict:
    return json.loads((fixtures_dir() / name).read_text(encoding="utf-8"))


_EXTRA_CONTENT: list[dict] = [
    {
        "content_id": "cnt_sivi_01",
        "title": "Derinlik Arttıkça Basınç",
        "source_platform": "EBA",
        "url": "https://example.org/sivi-01",
        "topic": "sivi_basinci",
        "target_misconception": None,
        "format": "short_video",
        "duration_min": 5,
        "difficulty": "easy",
        "why_template": "Derinlik ile basınç ilişkisini kısa bir videoyla gösterir.",
    },
    {
        "content_id": "cnt_sivi_07",
        "title": "Baraj Duvarları Neden Kalın?",
        "source_platform": "Fenigma",
        "url": "https://example.org/sivi-07",
        "topic": "sivi_basinci",
        "target_misconception": "sivi_basinci_kap_sekline_baglidir",
        "format": "reading",
        "duration_min": 12,
        "difficulty": "hard",
        "why_template": "Gerçek hayat örneğiyle derinlik etkisini tartışır.",
    },
    {
        "content_id": "cnt_kati_02",
        "title": "Kar Ayakkabısı Deneyi",
        "source_platform": "EBA",
        "url": "https://example.org/kati-02",
        "topic": "kati_basinci",
        "target_misconception": "kati_basinci_sadece_agirliga_baglidir",
        "format": "experiment",
        "duration_min": 6,
        "difficulty": "easy",
        "why_template": "Yüzey alanının basınca etkisini deneyle gösterir.",
    },
]


class InMemoryStore:
    """Implements every data port + DemoResetService + HealthProbe."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._seed_twins = {
            t.student_id: t
            for t in [StudentTwin.model_validate(_load("student_twin.initial.json"))]
        }
        self._contents = [ContentTwin.model_validate(_load("content_twin.example.json"))] + [
            ContentTwin.model_validate(c) for c in _EXTRA_CONTENT
        ]
        self._twins: dict[str, StudentTwin] = {}
        self._evidence: dict[str, LearningEvidence] = {}  # session_id -> evidence
        self._sessions: dict[str, SimulationSession] = {}
        self._reset_all()

    def _reset_all(self) -> None:
        self._twins = {k: v.model_copy(deep=True) for k, v in self._seed_twins.items()}
        self._evidence.clear()
        self._sessions.clear()

    # StudentTwinRepository
    def get(self, student_id: str) -> StudentTwin | None:
        twin = self._twins.get(student_id)
        return twin.model_copy(deep=True) if twin else None

    def list_all(self) -> list[StudentTwin]:
        return [t.model_copy(deep=True) for t in self._twins.values()]

    # ContentTwinRepository
    def list_by_topic(self, topic: Topic) -> list[ContentTwin]:
        return [c.model_copy() for c in self._contents if c.topic == topic]

    # LearningEvidenceRepository
    def list_for_student(self, student_id: str) -> list[LearningEvidence]:
        return [e for e in self._evidence.values() if e.student_id == student_id]

    def get_for_session(self, session_id: str) -> LearningEvidence | None:
        return self._evidence.get(session_id)

    def record_with_twin(
        self,
        session_id: str,
        transcript_hash: str,
        evidence: LearningEvidence,
        updated_twin: StudentTwin,
    ) -> bool:
        with self._lock:
            if session_id in self._evidence:
                return False
            self._evidence[session_id] = evidence
            self._twins[updated_twin.student_id] = updated_twin.model_copy(deep=True)
            return True

    # SimulationSessionRepository
    def create(self, session: SimulationSession) -> None:
        self._sessions[session.session_id] = copy.deepcopy(session)

    def get_session(self, session_id: str) -> SimulationSession | None:
        s = self._sessions.get(session_id)
        return copy.deepcopy(s) if s else None

    def save(self, session: SimulationSession) -> None:
        self._sessions[session.session_id] = copy.deepcopy(session)

    # DemoResetService
    def reset(self, student_id: str) -> None:
        with self._lock:
            self._reset_all()

    # HealthProbe
    def health(self) -> ComponentHealth:
        return ComponentHealth.mock


class SessionRepoView:
    """Adapts InMemoryStore to SimulationSessionRepository (get() name clash)."""

    def __init__(self, store: InMemoryStore) -> None:
        self._s = store

    def create(self, session: SimulationSession) -> None:
        self._s.create(session)

    def get(self, session_id: str) -> SimulationSession | None:
        return self._s.get_session(session_id)

    def save(self, session: SimulationSession) -> None:
        self._s.save(session)


# --------------------------------------------------------------------------- #
# AI fakes
# --------------------------------------------------------------------------- #

_DEPTH_WORDS = ("derinlik", "yükseklik", "derin")
_DENSITY_WORDS = ("yoğunluk", "yoğun")


class FakeKikoChat:
    """Keyword-based placeholder for SEMRA-AI-02/03. Never gives the answer."""

    def reply(self, session: SimulationSession, student_message: str) -> KikoTurn:
        text = student_message.lower()
        state = session.state
        if state in (SimulationState.misconception_present, SimulationState.depth_probe):
            if any(w in text for w in _DEPTH_WORDS):
                return KikoTurn(
                    "Güzel gözlem! Peki aynı derinlikte su yerine zeytinyağı olsaydı "
                    "dipteki basınç sence değişir miydi? Neden?",
                    SimulationState.density_transfer,
                    KikoMood.curious,
                    False,
                )
            return KikoTurn(
                "İki kapta suyun yüksekliği aynı. Dipteki basıncı belirleyen şey suyun "
                "miktarı mı, yoksa yüzeyden dibe olan mesafe mi olabilir?",
                SimulationState.depth_probe,
                KikoMood.thinking,
                False,
            )
        if state == SimulationState.density_transfer:
            if any(w in text for w in _DENSITY_WORDS):
                return KikoTurn(
                    "Harika bir akıl yürütme! Düşünceni öğretmenine göstermek için "
                    "değerlendirmeye hazırız.",
                    SimulationState.ready_to_evaluate,
                    KikoMood.happy,
                    False,
                )
            return KikoTurn(
                "Zeytinyağı sudan daha hafif hissettiriyor. Sıvının hangi özelliği "
                "dipteki basıncı etkiliyor olabilir?",
                SimulationState.density_transfer,
                KikoMood.thinking,
                False,
            )
        return KikoTurn(
            "Bu görevi tamamladın. Değerlendirme sonucunu bekleyelim.",
            state,
            KikoMood.happy,
            False,
        )


class FakeEvidenceEvaluator:
    """Deterministic placeholder for SEMRA-AI-04. Quote is taken verbatim from transcript."""

    def evaluate(self, session: SimulationSession) -> EvaluationResult:
        student_msgs = [m.text for m in session.transcript if m.role.value == "student"]
        resolved = session.state in (
            SimulationState.ready_to_evaluate,
            SimulationState.completed,
        )
        quote = next(
            (m for m in reversed(student_msgs) if any(w in m.lower() for w in _DENSITY_WORDS)),
            student_msgs[-1],
        )[:500]
        independent = session.performance_type is PerformanceType.independent
        evidence = LearningEvidence(
            evidence_id="ev_fake",  # backend overwrites ids; never trust the evaluator
            student_id=session.student_id,
            topic=session.topic,
            scenario_id=session.scenario_id,
            performance_type=session.performance_type,
            misconception_resolved=resolved,
            resolved_tag="sivi_basinci_kap_sekline_baglidir" if resolved else None,
            confidence_delta=35 if resolved else 0,
            student_quote=quote,
            ai_reasoning=(
                "Öğrenci kap genişliği ile derinliği ayırdı ve yoğunluğa transfer etti."
                if resolved
                else "Öğrenci henüz derinlik ve yoğunluk ilişkisini açıklamadı."
            ),
            teacher_flag=(
                TeacherFlag.ready_for_gaz_basinci
                if resolved and independent
                else TeacherFlag.needs_teacher_review
            ),
        )
        return EvaluationResult(evidence=evidence, fallback_used=False)
