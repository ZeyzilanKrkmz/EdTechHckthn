"""Örnek sınıf 8-A (K-021, K-3): Ece + 23 sentetik öğrenci. Gerçek öğrenci verisi değildir.

Her öğrencinin konuşması gerçek durum makinesi ve değerlendiriciden geçer; kanıtlar elle
yazılmaz, sistemin kendisi üretir. Cümleler testli ifade bataryasından seçilir. Dağılım:
8 ipucusuz çözen, 6 yoğunlukta ipucu alan, 5 derinlikte takılan, 3 geri çeken / yetersiz,
2 henüz denemeyen. Aynı çağrı her zaman aynı sınıfı üretir (rastgelelik yok).

Bu modül AI servislerinin ve demonun girdisidir; veritabanı tohumu değildir (Gizem: G-6).
Twin skorları gösterim içindir: bağımsız kanıt +35, destekli kanıt yalnız destekli skoru artırır.
"""

from __future__ import annotations

from app.ai.config import AISettings
from app.ai.evaluator import build_evidence_evaluator
from app.ai.teacher.context import ClassContext
from app.models import (
    ChatMessage,
    ChatRole,
    KikoMood,
    KikoState,
    LearningEvidence,
    MasteryStatus,
    PerformanceType,
    SimulationState,
    StudentTwin,
    Topic,
    TopicMastery,
    Zone,
)
from app.orchestration.ports import SimulationSession
from app.simulation.state_machine import replay

CLASS_ID = "cls_8a"
CLASS_NAME = "8-A"
TAG = "sivi_basinci_kap_sekline_baglidir"
START = "Başlayalım!"

_DEPTH_OK = [
    "Derinlik aynı olduğu için basınç aynı.",
    "İkisinde de basınç aynı çünkü derinlikleri aynı.",
    "Kabın genişliği önemli değil, önemli olan suyun yüksekliği.",
    "Dar ya da geniş fark etmez, önemli olan suyun ne kadar yüksek olduğu.",
]
_DENSITY_OK = [
    "Tuzlu su daha yoğun olduğu için dipteki basınç daha yüksek.",
    "Tuzlu suda basınç daha fazla çünkü tuzlu su daha ağır.",
    "Tuzlu su tatlı sudan daha yoğun, bu yüzden basınç daha büyük.",
]
_WIDE = "Geniş tankta daha çok su var, basınç orada daha fazla."

# (ad, öğrenci mesajları) — Ece ilk sırada; mesajı olmayan öğrenci henüz denemedi.
_ROSTER: list[tuple[str, str, list[str]]] = [
    ("stu_ece_8a", "Ece", [START, _DEPTH_OK[0], _DENSITY_OK[0]]),
    *[
        (sid, name, [START, _DEPTH_OK[i % 4], _DENSITY_OK[i % 3]])
        for i, (sid, name) in enumerate(
            [
                ("stu_ali_8a", "Ali"),
                ("stu_zeynep_8a", "Zeynep"),
                ("stu_mert_8a", "Mert"),
                ("stu_elif_8a", "Elif"),
                ("stu_can_8a", "Can"),
                ("stu_defne_8a", "Defne"),
                ("stu_emir_8a", "Emir"),
            ],
            start=1,
        )
    ],
    *[
        (sid, name, [START, _DEPTH_OK[i % 4], "Aynıdır herhalde.", _DENSITY_OK[i % 3]])
        for i, (sid, name) in enumerate(
            [
                ("stu_ada_8a", "Ada"),
                ("stu_kerem_8a", "Kerem"),
                ("stu_nil_8a", "Nil"),
                ("stu_baran_8a", "Baran"),
                ("stu_irmak_8a", "Irmak"),
                ("stu_yigit_8a", "Yiğit"),
            ]
        )
    ],
    *[
        (sid, name, [START, _WIDE, "Bilmiyorum."])
        for sid, name in [
            ("stu_asli_8a", "Aslı"),
            ("stu_berk_8a", "Berk"),
            ("stu_cemre_8a", "Cemre"),
            ("stu_doruk_8a", "Doruk"),
            ("stu_ekin_8a", "Ekin"),
        ]
    ],
    *[
        (sid, name, [START, _DEPTH_OK[0], _DENSITY_OK[0], "Yok aslında geniş olanda daha fazla."])
        for sid, name in [("stu_ferhat_8a", "Ferhat"), ("stu_gizem_8a", "Gizem")]
    ],
    ("stu_hakan_8a", "Hakan", [START, _DEPTH_OK[2], "Aynıdır herhalde."]),
    ("stu_ipek_8a", "İpek", []),
    ("stu_kaan_8a", "Kaan", []),
]


def _session(student_id: str, messages: list[str]) -> SimulationSession:
    transcript: list[ChatMessage] = []
    state = SimulationState.misconception_present
    for step in replay(messages):
        transcript.append(ChatMessage(role=ChatRole.student, text=step.text))
        transcript.append(ChatMessage(role=ChatRole.kiko, text="Peki, sence?"))
        state = step.turn.state
    return SimulationSession(
        session_id=f"ses_{student_id.removeprefix('stu_')}_1",
        student_id=student_id,
        scenario_id="derin_deniz_baraj_01",
        topic=Topic.sivi_basinci,
        performance_type=PerformanceType.independent,
        state=state,
        transcript=transcript,
    )


def _twin(student_id: str, name: str, ev: LearningEvidence | None) -> StudentTwin:
    independent, assisted, active = 35, 70, [TAG]
    status = MasteryStatus.needs_simulation
    if ev is not None and ev.misconception_resolved:
        active = []
        status = MasteryStatus.in_progress
        if ev.performance_type is PerformanceType.independent:
            independent = 70
        else:
            assisted = 100
    return StudentTwin(
        student_id=student_id,
        name=name,
        grade=8,
        topic_mastery={
            Topic.sivi_basinci: TopicMastery(
                assisted_score=assisted,
                independent_score=independent,
                status=status,
                active_misconceptions=active,
            )
        },
        kiko_state=KikoState(
            energy_level=60, current_zone=Zone.derin_deniz_ussu, mood=KikoMood.curious
        ),
    )


def build_sample_class() -> ClassContext:
    evaluator = build_evidence_evaluator(AISettings.from_env({"MOCK_MODE": "true"}))
    twins: list[StudentTwin] = []
    evidences: list[LearningEvidence] = []
    sessions: list[SimulationSession] = []
    for student_id, name, messages in _ROSTER:
        ev: LearningEvidence | None = None
        if messages:
            session = _session(student_id, messages)
            sessions.append(session)
            ev = evaluator.evaluate(session).evidence
            evidences.append(ev)
        twins.append(_twin(student_id, name, ev))
    return ClassContext(
        class_id=CLASS_ID,
        class_name=CLASS_NAME,
        is_sample=True,
        twins=twins,
        evidences=evidences,
        sessions=sessions,
    )
