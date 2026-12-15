from unittest.mock import patch

from jobagent.models import Job, ScoreResult
from jobagent.scorer import score_job


def _job(**kw) -> Job:
    defaults = dict(company="TestCo", title="Backend Intern", url="https://x.com/1", source="test",
                    location="Bangalore, India", description="Node.js Express MongoDB fresher role")
    defaults.update(kw)
    return Job(**defaults)


def test_score_job_good_match():
    mock_result = ScoreResult(score=85, reason="Strong match for fresher backend role")
    with patch("jobagent.scorer.complete_structured", return_value=mock_result):
        score, reason = score_job(_job())
        assert score == 85
        assert "match" in reason.lower()


def test_score_job_bad_match():
    mock_result = ScoreResult(score=15, reason="Requires 5+ years experience")
    with patch("jobagent.scorer.complete_structured", return_value=mock_result):
        score, reason = score_job(_job())
        assert score == 15


def test_score_job_error_fallback():
    with patch("jobagent.scorer.complete_structured", side_effect=Exception("API down")):
        score, reason = score_job(_job())
        assert score == 0
        assert "error" in reason.lower()
