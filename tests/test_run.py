import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from jobagent.models import Job, ScoreResult, AuthenticityResult
from jobagent.run import run


def test_run_pipeline():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db_path = Path(tmp.name)

    mock_jobs = [
        Job(company="TestCo", title="Backend Intern", url="https://test.com/run-1", source="remoteok",
            location="Bangalore, India", description="Node.js Express MongoDB. Freshers welcome."),
    ]
    mock_score = ScoreResult(score=75, reason="Decent match")
    mock_auth = AuthenticityResult(authenticity_score=85, red_flags=[])
    mock_tg = MagicMock()
    mock_tg.status_code = 200

    with patch("jobagent.agent.remoteok.fetch", return_value=mock_jobs), \
         patch("jobagent.agent.remotive.fetch", return_value=[]), \
         patch("jobagent.agent.arbeitnow.fetch", return_value=[]), \
         patch("jobagent.agent.themuse.fetch", return_value=[]), \
         patch("jobagent.agent.jsearch.fetch", return_value=[]), \
         patch("jobagent.agent.greenhouse.fetch_live", return_value=[]), \
         patch("jobagent.agent.lever.fetch_live", return_value=[]), \
         patch("jobagent.agent.ashby.fetch_live", return_value=[]), \
         patch("jobagent.scorer.complete_structured", return_value=mock_score), \
         patch("jobagent.authenticity.complete_structured", return_value=mock_auth), \
         patch("jobagent.notify.TELEGRAM_BOT_TOKEN", "fake"), \
         patch("jobagent.notify.TELEGRAM_CHAT_ID", "fake"), \
         patch("jobagent.notify.requests.post", return_value=mock_tg):
        result = run(db_path)
        assert "notified" in result
        assert len(result["notified"]) >= 1


def test_run_idempotent():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db_path = Path(tmp.name)

    mock_jobs = [
        Job(company="TestCo", title="Backend Intern", url="https://test.com/run-2", source="remoteok",
            location="Remote", description="Node.js fresher role"),
    ]
    mock_score = ScoreResult(score=70, reason="OK match")
    mock_auth = AuthenticityResult(authenticity_score=80, red_flags=[])
    mock_tg = MagicMock()
    mock_tg.status_code = 200

    patches = [
        patch("jobagent.agent.remoteok.fetch", return_value=mock_jobs),
        patch("jobagent.agent.remotive.fetch", return_value=[]),
        patch("jobagent.agent.arbeitnow.fetch", return_value=[]),
        patch("jobagent.agent.themuse.fetch", return_value=[]),
        patch("jobagent.agent.jsearch.fetch", return_value=[]),
        patch("jobagent.agent.greenhouse.fetch_live", return_value=[]),
        patch("jobagent.agent.lever.fetch_live", return_value=[]),
        patch("jobagent.agent.ashby.fetch_live", return_value=[]),
        patch("jobagent.scorer.complete_structured", return_value=mock_score),
        patch("jobagent.authenticity.complete_structured", return_value=mock_auth),
        patch("jobagent.notify.TELEGRAM_BOT_TOKEN", "fake"),
        patch("jobagent.notify.TELEGRAM_CHAT_ID", "fake"),
        patch("jobagent.notify.requests.post", return_value=mock_tg),
    ]
    for p in patches:
        p.start()
    try:
        result1 = run(db_path)
        result2 = run(db_path)
        assert len(result1["notified"]) >= 1
        assert len(result2["notified"]) == 0
    finally:
        for p in patches:
            p.stop()
