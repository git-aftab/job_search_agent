import json
from pathlib import Path

import requests

from jobagent.config import THEMUSE_API
from jobagent.models import Job


def fetch(category: str = "Engineering", level: str = "Entry Level") -> list[Job]:
    resp = requests.get(
        THEMUSE_API,
        params={"category": category, "level": level, "page": 0},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return parse_response(data)


def parse_response(data: dict) -> list[Job]:
    jobs = []
    for item in data.get("results", []):
        title = item.get("name", "")
        refs = item.get("refs", {})
        url = refs.get("landing_page", "")
        if not title or not url:
            continue

        company_info = item.get("company", {})
        locations = item.get("locations", [])
        location_str = ", ".join(loc.get("name", "") for loc in locations) if locations else ""
        levels = item.get("levels", [])
        seniority = levels[0].get("short_name", "") if levels else ""

        contents = item.get("contents", "")

        jobs.append(
            Job(
                company=company_info.get("name", "Unknown"),
                title=title,
                url=url,
                source="themuse",
                location=location_str,
                description=contents[:1000],
                seniority=seniority,
                posted_at=item.get("publication_date", ""),
            )
        )
    return jobs


def ingest(json_path: Path) -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data)
