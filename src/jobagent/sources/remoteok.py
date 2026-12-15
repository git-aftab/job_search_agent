import json
from pathlib import Path

import requests

from jobagent.config import REMOTEOK_API
from jobagent.models import Job


def fetch(query: str = "") -> list[Job]:
    url = REMOTEOK_API
    if query:
        url = f"{url}?tag={query}"
    resp = requests.get(url, headers={"User-Agent": "jobagent/0.2"}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict) and "legal" in data[0]:
        data = data[1:]
    return parse_response(data)


def parse_response(data: list[dict]) -> list[Job]:
    jobs = []
    for item in data:
        if not isinstance(item, dict):
            continue
        company = item.get("company", "Unknown")
        title = item.get("position", item.get("title", ""))
        url = item.get("url", item.get("apply_url", ""))
        if not title or not url:
            continue
        jobs.append(
            Job(
                company=company,
                title=title,
                url=url,
                source="remoteok",
                location=item.get("location", "Remote"),
                description=item.get("description", "")[:1000],
                posted_at=item.get("date", ""),
            )
        )
    return jobs


def ingest(json_path: Path) -> list[Job]:
    data = json.loads(json_path.read_text())
    if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict) and "legal" in data[0]:
        data = data[1:]
    return parse_response(data)
