from unittest.mock import patch

from jobagent.models import Job, AuthenticityResult
from jobagent.authenticity import check_authenticity, _rule_based_flags, _has_free_mail_contact


def _job(**kw) -> Job:
    defaults = dict(company="TestCo", title="Backend Intern", url="https://testco.com/j/1", source="test",
                    description="Join our engineering team")
    defaults.update(kw)
    return Job(**defaults)


def test_clean_job():
    mock_result = AuthenticityResult(authenticity_score=90, red_flags=[])
    with patch("jobagent.authenticity.complete_structured", return_value=mock_result):
        score, flags = check_authenticity(_job())
        assert score == 90
        assert flags == []


def test_registration_fee_flag():
    job = _job(description="Apply now! Registration fee of INR 500 required")
    flags = _rule_based_flags(job)
    assert "Charges registration fee" in flags


def test_whatsapp_only_flag():
    job = _job(description="Contact us on WhatsApp only for interview details")
    flags = _rule_based_flags(job)
    assert "WhatsApp-only contact" in flags


def test_free_mail_contact():
    assert _has_free_mail_contact("Contact hr@gmail.com for details") is True
    assert _has_free_mail_contact("Contact hr@techcorp.com for details") is False


def test_multiple_red_flags_reduce_score():
    job = _job(description="Registration fee required. WhatsApp only. Contact jobs@gmail.com")
    mock_result = AuthenticityResult(authenticity_score=80, red_flags=["Suspicious posting"])
    with patch("jobagent.authenticity.complete_structured", return_value=mock_result):
        score, flags = check_authenticity(job)
        assert len(flags) >= 3
        assert score < 80


def test_llm_error_fallback():
    with patch("jobagent.authenticity.complete_structured", side_effect=Exception("API error")):
        score, flags = check_authenticity(_job())
        assert score == 50
        assert flags == []
