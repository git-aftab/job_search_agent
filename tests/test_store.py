import tempfile
from pathlib import Path

from jobagent.models import Job
from jobagent.store import JobStore


def _make_store() -> JobStore:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    return JobStore(Path(tmp.name))


def _sample_job(**overrides) -> Job:
    defaults = dict(company="Acme", title="Backend Intern", url="https://acme.com/j/1", source="greenhouse")
    defaults.update(overrides)
    return Job(**defaults)


def test_add_and_retrieve():
    store = _make_store()
    job = _sample_job()
    assert store.add(job) is True
    jobs = store.get_all()
    assert len(jobs) == 1
    assert jobs[0].company == "Acme"
    store.close()


def test_dedupe():
    store = _make_store()
    job = _sample_job()
    assert store.add(job) is True
    assert store.add(job) is False
    assert len(store.get_all()) == 1
    store.close()


def test_exists():
    store = _make_store()
    job = _sample_job()
    store.add(job)
    assert store.exists("Acme", "Backend Intern", "https://acme.com/j/1") is True
    assert store.exists("Other", "Backend Intern", "https://acme.com/j/1") is False
    store.close()


def test_update_score():
    store = _make_store()
    store.add(_sample_job())
    store.update_score("https://acme.com/j/1", 85, "Great match")
    jobs = store.get_all()
    assert jobs[0].score == 85
    assert jobs[0].score_reason == "Great match"
    store.close()


def test_update_authenticity():
    store = _make_store()
    store.add(_sample_job())
    store.update_authenticity("https://acme.com/j/1", 70, ["free-mail contact"])
    jobs = store.get_all()
    assert jobs[0].authenticity_score == 70
    assert jobs[0].red_flags == ["free-mail contact"]
    store.close()


def test_mark_notified():
    store = _make_store()
    store.add(_sample_job())
    store.mark_notified("https://acme.com/j/1")
    assert len(store.get_unnotified()) == 0
    store.close()


def test_get_unnotified_min_score():
    store = _make_store()
    store.add(_sample_job(url="https://acme.com/j/1"))
    store.add(_sample_job(url="https://acme.com/j/2", title="Frontend Intern"))
    store.update_score("https://acme.com/j/1", 80, "Good")
    store.update_score("https://acme.com/j/2", 30, "Weak")
    unnotified = store.get_unnotified(min_score=50)
    assert len(unnotified) == 1
    assert unnotified[0].score == 80
    store.close()


def test_eval_status_lifecycle():
    store = _make_store()
    store.add(_sample_job())
    store.mark_passed_filter("https://acme.com/j/1")
    pending = store.get_pending_scoring()
    assert len(pending) == 1

    store.set_eval_status("https://acme.com/j/1", "processing")
    assert len(store.get_pending_scoring()) == 0

    store.set_eval_status("https://acme.com/j/1", "completed")
    assert len(store.get_pending_scoring()) == 0
    store.close()


def test_auth_status_lifecycle():
    store = _make_store()
    store.add(_sample_job())
    store.mark_passed_filter("https://acme.com/j/1")
    pending = store.get_pending_auth()
    assert len(pending) == 1

    store.set_auth_status("https://acme.com/j/1", "completed")
    assert len(store.get_pending_auth()) == 0
    store.close()


def test_reset_eval_status():
    store = _make_store()
    store.add(_sample_job())
    store.mark_passed_filter("https://acme.com/j/1")
    store.update_score("https://acme.com/j/1", 80, "Good")
    store.set_eval_status("https://acme.com/j/1", "completed")
    assert len(store.get_pending_scoring()) == 0

    store.reset_eval_status()
    pending = store.get_pending_scoring()
    assert len(pending) == 1
    assert pending[0].score == 0
    store.close()


def test_get_completed_unnotified():
    store = _make_store()
    store.add(_sample_job(url="https://acme.com/j/1"))
    store.add(_sample_job(url="https://acme.com/j/2", title="Frontend Intern"))
    store.mark_passed_filter("https://acme.com/j/1")
    store.mark_passed_filter("https://acme.com/j/2")
    store.update_score("https://acme.com/j/1", 80, "Good")
    store.update_score("https://acme.com/j/2", 30, "Weak")
    store.set_eval_status("https://acme.com/j/1", "completed")
    store.set_eval_status("https://acme.com/j/2", "completed")

    worthy = store.get_completed_unnotified(min_score=50)
    assert len(worthy) == 1
    assert worthy[0].score == 80
    store.close()
