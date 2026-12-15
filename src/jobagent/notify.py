import os

import requests

from jobagent.models import Job

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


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
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")

    if not token or not chat_id:
        return False

    message = format_message(job)
    resp = requests.post(
        TELEGRAM_API.format(token=token),
        json={
            "chat_id": chat_id,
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
