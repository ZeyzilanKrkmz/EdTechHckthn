import pytest

from app.db import seed
from app.models import ErrorCode, Topic
from app.repositories import postgres
from test_repositories import ECE, EVIDENCE, HASH, TWIN, _improved_twin, _raises, _session, repos  # noqa: F401


def _progress(repos):
    repos.sessions.create(_session())
    repos.evidence.record_with_twin("ses_1", HASH, EVIDENCE, _improved_twin())


def test_reset_restores_initial_state_and_is_repeatable(repos):
    for _ in range(2):
        _progress(repos)
        repos.demo_reset.reset(ECE)

        assert repos.twins.get(ECE) == TWIN
        assert repos.twins.get(ECE).topic_mastery[Topic.sivi_basinci].independent_score == 35
        assert repos.evidence.list_for_student(ECE) == []
        assert repos.sessions.get("ses_1") is None


def test_reset_of_unknown_student_changes_nothing(repos):
    _progress(repos)
    _raises(ErrorCode.not_found, lambda: repos.demo_reset.reset("stu_yok"))
    assert repos.evidence.list_for_student(ECE) == [EVIDENCE]


def test_interrupted_reset_commits_nothing(repos, monkeypatch):
    if not isinstance(repos, postgres.PostgresRepositories):
        pytest.skip("transaction davranışı PostgreSQL'e özgü")
    _progress(repos)

    def boom(*args):
        raise RuntimeError("reset yarıda kaldı")

    # Silmeler yapıldıktan sonra, en son adımda patlar.
    monkeypatch.setattr(seed, "write_contents", boom)
    with pytest.raises(RuntimeError):
        repos.demo_reset.reset(ECE)

    assert repos.twins.get(ECE) == _improved_twin()
    assert repos.evidence.list_for_student(ECE) == [EVIDENCE]
    assert repos.sessions.get("ses_1") is not None
