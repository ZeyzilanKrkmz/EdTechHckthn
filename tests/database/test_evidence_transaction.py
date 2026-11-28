import threading

import pytest

from app.errors import DomainError
from app.models import ErrorCode, PerformanceType, Topic
from app.repositories import postgres
from test_repositories import ECE, EVIDENCE, HASH, TWIN, _improved_twin, _raises, _session, repos  # noqa: F401

SIVI = Topic.sivi_basinci


def _evidence(number, **changes):
    return EVIDENCE.model_copy(update={"evidence_id": f"ev_{number}", **changes})


def _unchanged(repos):
    assert repos.twins.get(ECE) == TWIN
    assert repos.evidence.list_for_student(ECE) == []


def test_assisted_evidence_cannot_raise_independent_score(repos):
    repos.sessions.create(_session())
    assisted = _evidence(1, performance_type=PerformanceType.assisted)
    _raises(
        ErrorCode.conflict,
        lambda: repos.evidence.record_with_twin("ses_1", HASH, assisted, _improved_twin()),
    )
    _unchanged(repos)


def test_stale_twin_from_second_session_is_rejected(repos):
    repos.sessions.create(_session())
    repos.sessions.create(_session(session_id="ses_2"))
    assert repos.evidence.record_with_twin("ses_1", HASH, _evidence(1), _improved_twin())
    # İkinci hesap da 35'ten yapıldı: yazılırsa ilk artış kaybolurdu.
    _raises(
        ErrorCode.conflict,
        lambda: repos.evidence.record_with_twin("ses_2", HASH, _evidence(2), _improved_twin()),
    )
    assert repos.evidence.list_for_student(ECE) == [_evidence(1)]
    assert repos.twins.get(ECE) == _improved_twin()


def test_failed_twin_update_rolls_back_evidence(repos, monkeypatch):
    if not isinstance(repos, postgres.PostgresRepositories):
        pytest.skip("transaction davranışı PostgreSQL'e özgü")
    repos.sessions.create(_session())

    def boom(*args):
        raise RuntimeError("yazım yarıda kaldı")

    monkeypatch.setattr(postgres, "_save_twin", boom)
    with pytest.raises(RuntimeError):
        repos.evidence.record_with_twin("ses_1", HASH, _evidence(1), _improved_twin())
    _unchanged(repos)


def _race(calls):
    barrier = threading.Barrier(len(calls))
    results = []

    def run(call):
        barrier.wait(timeout=10)
        try:
            results.append(call())
        except DomainError as error:
            results.append(error.code)

    threads = [threading.Thread(target=run, args=(call,)) for call in calls]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    return sorted(results, key=str)


@pytest.mark.parametrize("attempt", range(5))
def test_concurrent_writes(repos, attempt):
    repos.sessions.create(_session())
    repos.sessions.create(_session(session_id="ses_2"))

    def record(session_id, number):
        return lambda: repos.evidence.record_with_twin(
            session_id, HASH, _evidence(number), _improved_twin()
        )

    # Aynı oturum iki kez: biri yazar, diğeri no-op.
    assert _race([record("ses_1", 1), record("ses_1", 1)]) == [False, True]
    # Başka oturum eski hesapla: reddedilir, skor tek artışta kalır.
    assert _race([record("ses_2", 2)]) == [ErrorCode.conflict]
    assert repos.twins.get(ECE).topic_mastery[SIVI].independent_score == 70


def test_concurrent_sessions_only_one_applies(repos):
    repos.sessions.create(_session())
    repos.sessions.create(_session(session_id="ses_2"))
    calls = [
        lambda s=s, n=n: repos.evidence.record_with_twin(s, HASH, _evidence(n), _improved_twin())
        for s, n in (("ses_1", 1), ("ses_2", 2))
    ]
    assert _race(calls) == [ErrorCode.conflict, True]
    assert len(repos.evidence.list_for_student(ECE)) == 1
