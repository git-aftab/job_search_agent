import json
from pathlib import Path

import requests

from jobagent.config import LEVER_API
from jobagent.models import Job


def fetch_live(company: str) -> list[Job]:
    url = LEVER_API.format(company=company)
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return parse_response(data, company)


def parse_response(data: list[dict], company_name: str = "") -> list[Job]:
    jobs = []
    for item in data:
        categories = item.get("categories", {})
        jobs.append(
            Job(
                company=company_name or "Unknown",
                title=item["text"],
                url=item["hostedUrl"],
                source="lever",
                location=categories.get("location", ""),
                description=item.get("description", "")[:1000],
                seniority=categories.get("commitment", "").lower(),
            )
        )
    return jobs


def ingest(json_path: Path, company_name: str = "FakeLeverCorp") -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data, company_name)
