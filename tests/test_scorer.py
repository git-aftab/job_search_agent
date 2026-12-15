import json
from unittest.mock import patch

from jobagent.models import Job
from jobagent.scorer import score_job


def _job(**kw) -> Job:
    defaults = dict(company="TestCo", title="Backend Intern", url="https://x.com/1", source="test",
                    location="Bangalore, India", description="Node.js Express MongoDB fresher role")
    defaults.update(kw)
    return Job(**defaults)


def test_score_job_good_match():
    mock_resp = json.dumps({"score": 85, "reason": "Strong match for fresher backend role"})
    with patch("jobagent.scorer.complete", return_value=mock_resp):
        score, reason = score_job(_job())
        assert score == 85
        assert "match" in reason.lower()


def test_score_job_bad_match():
    mock_resp = json.dumps({"score": 15, "reason": "Requires 5+ years experience"})
    with patch("jobagent.scorer.complete", return_value=mock_resp):
        score, reason = score_job(_job())
        assert score == 15


def test_score_job_clamped():
    mock_resp = json.dumps({"score": 150, "reason": "Over max"})
    with patch("jobagent.scorer.complete", return_value=mock_resp):
        score, _ = score_job(_job())
        assert score == 100


def test_score_job_parse_error():
    with patch("jobagent.scorer.complete", return_value="not json"):
        score, reason = score_job(_job())
        assert score == 0
        assert "parse error" in reason.lower()
