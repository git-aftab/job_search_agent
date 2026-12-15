import json
from pathlib import Path

import requests

from jobagent.config import ASHBY_API
from jobagent.models import Job


def fetch_live(company: str) -> list[Job]:
    url = ASHBY_API.format(company=company)
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return parse_response(data, company)


def parse_response(data: dict, company_name: str = "") -> list[Job]:
    jobs = []
    for item in data.get("results", data.get("jobs", [])):
        jobs.append(
            Job(
                company=company_name or "Unknown",
                title=item["title"],
                url=item.get("jobUrl", item.get("applyUrl", "")),
                source="ashby",
                location=item.get("location", ""),
                description=item.get("descriptionPlain", "")[:1000],
                seniority=item.get("employmentType", "").lower(),
                posted_at=item.get("publishedAt", ""),
            )
        )
    return jobs


def ingest(json_path: Path, company_name: str = "FakeAshby") -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data, company_name)
