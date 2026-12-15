import json
from pathlib import Path

import requests

from jobagent.config import REMOTIVE_API
from jobagent.models import Job


def fetch(category: str = "software-dev") -> list[Job]:
    resp = requests.get(
        REMOTIVE_API,
        params={"category": category, "limit": 50},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return parse_response(data)


def parse_response(data: dict) -> list[Job]:
    jobs = []
    for item in data.get("jobs", []):
        title = item.get("title", "")
        url = item.get("url", "")
        if not title or not url:
            continue
        jobs.append(
            Job(
                company=item.get("company_name", "Unknown"),
                title=title,
                url=url,
                source="remotive",
                location=item.get("candidate_required_location", "Remote"),
                description=item.get("description", "")[:1000],
                seniority=item.get("job_type", "").lower(),
                posted_at=item.get("publication_date", ""),
            )
        )
    return jobs


def ingest(json_path: Path) -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data)
