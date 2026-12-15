from unittest.mock import patch, MagicMock

from jobagent.models import Job
from jobagent.notify import format_message, send_telegram, notify_jobs


def _job(**kw) -> Job:
    defaults = dict(
        company="TestCo", title="Backend Intern", url="https://testco.com/j/1",
        source="test", location="Bangalore, India", score=80,
        score_reason="Good match", authenticity_score=90, red_flags=[],
    )
    defaults.update(kw)
    return Job(**defaults)


def test_format_message_clean():
    msg = format_message(_job())
    assert "Backend Intern" in msg
    assert "TestCo" in msg
    assert "80/100" in msg
    assert "90/100" in msg
    assert "⚠️" not in msg


def test_format_message_with_flags():
    msg = format_message(_job(red_flags=["WhatsApp-only contact"]))
    assert "⚠️" in msg
    assert "WhatsApp-only contact" in msg


def test_send_telegram_success():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    with patch("jobagent.notify.TELEGRAM_BOT_TOKEN", "fake-token"), \
         patch("jobagent.notify.TELEGRAM_CHAT_ID", "fake-chat"), \
         patch("jobagent.notify.requests.post", return_value=mock_resp) as mock_post:
        result = send_telegram(_job())
        assert result is True
        mock_post.assert_called_once()


def test_send_telegram_no_token():
    with patch("jobagent.notify.TELEGRAM_BOT_TOKEN", ""), \
         patch("jobagent.notify.TELEGRAM_CHAT_ID", ""):
        result = send_telegram(_job())
        assert result is False


def test_notify_jobs():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    with patch("jobagent.notify.TELEGRAM_BOT_TOKEN", "fake-token"), \
         patch("jobagent.notify.TELEGRAM_CHAT_ID", "fake-chat"), \
         patch("jobagent.notify.requests.post", return_value=mock_resp):
        jobs = [_job(title="Job A"), _job(title="Job B")]
        notified = notify_jobs(jobs)
        assert len(notified) == 2
