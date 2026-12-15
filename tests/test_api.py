import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from jobagent.api import app
from jobagent.models import Job
from jobagent.profile import UserProfile
from jobagent.store import JobStore


def _tmp_db() -> Path:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    return Path(tmp.name)


def _seed_jobs(db_path: Path):
    store = JobStore(db_path)
    store.add(Job(company="Acme", title="Backend Intern", url="https://acme.com/1", source="remoteok",
                  location="Bangalore, India", description="Node.js", score=80, score_reason="Good",
                  authenticity_score=90))
    store.add(Job(company="TestCo", title="Frontend Dev", url="https://test.com/2", source="lever",
                  location="Remote", description="React", score=60, score_reason="OK",
                  authenticity_score=70, red_flags=["free-mail contact"]))
    store.mark_passed_filter("https://acme.com/1")
    store.mark_passed_filter("https://test.com/2")
    store.close()


client = TestClient(app)


def test_get_profile_empty():
    db = _tmp_db()
    with patch("jobagent.api.DEFAULT_DB", db):
        resp = client.get("/api/profile")
        assert resp.status_code == 200
        assert resp.json()["profile"] is None


def test_save_and_get_profile():
    db = _tmp_db()
    with patch("jobagent.api.DEFAULT_DB", db):
        resp = client.post("/api/profile", json={
            "skills": ["Python", "React"],
            "roles": ["Backend"],
            "experience_level": "fresher",
            "locations": ["India"],
            "exclude_keywords": ["paid training"],
        })
        assert resp.status_code == 200
        assert resp.json()["ok"] is True

        resp = client.get("/api/profile")
        profile = resp.json()["profile"]
        assert "Python" in profile["skills"]
        assert profile["experience_level"] == "fresher"


def test_list_jobs():
    db = _tmp_db()
    _seed_jobs(db)
    with patch("jobagent.api.DEFAULT_DB", db):
        resp = client.get("/api/jobs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["jobs"]) == 2


def test_list_jobs_filter_source():
    db = _tmp_db()
    _seed_jobs(db)
    with patch("jobagent.api.DEFAULT_DB", db):
        resp = client.get("/api/jobs?source=remoteok")
        data = resp.json()
        assert data["total"] == 1
        assert data["jobs"][0]["source"] == "remoteok"


def test_list_jobs_filter_min_score():
    db = _tmp_db()
    _seed_jobs(db)
    with patch("jobagent.api.DEFAULT_DB", db):
        resp = client.get("/api/jobs?min_score=70")
        data = resp.json()
        assert data["total"] == 1
        assert data["jobs"][0]["score"] >= 70


def test_job_stats():
    db = _tmp_db()
    _seed_jobs(db)
    with patch("jobagent.api.DEFAULT_DB", db):
        resp = client.get("/api/jobs/stats")
        assert resp.status_code == 200
        stats = resp.json()
        assert stats["total"] == 2
        assert "by_source" in stats


def test_run_status():
    resp = client.get("/api/run/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "running" in data
    assert "logs" in data


def test_get_settings():
    resp = client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert "min_score" in data
    assert "llm_provider" in data
