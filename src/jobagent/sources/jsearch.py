import json
from pathlib import Path

import requests

from jobagent.config import JSEARCH_API, JSEARCH_API_HOST, JSEARCH_API_KEY
from jobagent.models import Job


def fetch(query: str = "backend intern india", num_pages: int = 1) -> list[Job]:
    if not JSEARCH_API_KEY:
        return []
    resp = requests.get(
        JSEARCH_API,
        headers={
            "x-rapidapi-key": JSEARCH_API_KEY,
            "x-rapidapi-host": JSEARCH_API_HOST,
        },
        params={
            "query": query,
            "page": "1",
            "num_pages": str(num_pages),
            "date_posted": "week",
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return parse_response(data)


def parse_response(data: dict) -> list[Job]:
    jobs = []
    for item in data.get("data", []):
        title = item.get("job_title", "")
        url = item.get("job_apply_link", item.get("job_google_link", ""))
        if not title or not url:
            continue
        jobs.append(
            Job(
                company=item.get("employer_name", "Unknown"),
                title=title,
                url=url,
                source="jsearch",
                location=f"{item.get('job_city', '')}, {item.get('job_country', '')}".strip(", "),
                description=item.get("job_description", "")[:1000],
                seniority=item.get("job_employment_type", "").lower(),
                posted_at=item.get("job_posted_at_datetime_utc", ""),
            )
        )
    return jobs


def ingest(json_path: Path) -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data)
