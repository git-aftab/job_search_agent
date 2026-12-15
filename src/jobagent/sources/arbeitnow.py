import json
from pathlib import Path

import requests

from jobagent.config import ARBEITNOW_API
from jobagent.models import Job


def fetch(page: int = 1) -> list[Job]:
    resp = requests.get(
        ARBEITNOW_API,
        params={"page": page},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return parse_response(data)


def parse_response(data: dict) -> list[Job]:
    jobs = []
    for item in data.get("data", []):
        title = item.get("title", "")
        url = item.get("url", "")
        if not title or not url:
            continue
        jobs.append(
            Job(
                company=item.get("company_name", "Unknown"),
                title=title,
                url=url,
                source="arbeitnow",
                location=item.get("location", ""),
                description=item.get("description", "")[:1000],
                posted_at=item.get("created_at", ""),
            )
        )
    return jobs


def ingest(json_path: Path) -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data)
