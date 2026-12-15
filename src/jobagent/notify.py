import requests

from jobagent.config import TELEGRAM_API_URL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from jobagent.models import Job


def format_message(job: Job) -> str:
    flags = ""
    if job.red_flags:
        flags = "\n⚠️ Flags: " + ", ".join(job.red_flags)

    return (
        f"🔔 *{job.title}* at {job.company}\n"
        f"📍 {job.location or 'Not specified'}\n"
        f"📊 Score: {job.score}/100 — {job.score_reason}\n"
        f"✅ Authenticity: {job.authenticity_score}/100"
        f"{flags}\n"
        f"🔗 [Apply]({job.url})"
    )


def send_telegram(job: Job) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return False

    message = format_message(job)
    resp = requests.post(
        TELEGRAM_API_URL.format(token=TELEGRAM_BOT_TOKEN),
        json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        },
        timeout=10,
    )
    return resp.status_code == 200


def notify_jobs(jobs: list[Job]) -> list[Job]:
    notified = []
    for job in jobs:
        if send_telegram(job):
            notified.append(job)
    return notified
