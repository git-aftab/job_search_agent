import json
from pathlib import Path

from jobagent.models import Job


def parse_response(data: dict, company_name: str = "") -> list[Job]:
    jobs = []
    for item in data.get("results", []):
        jobs.append(
            Job(
                company=company_name or "Unknown",
                title=item["title"],
                url=item["jobUrl"],
                source="ashby",
                location=item.get("location", ""),
                description=item.get("descriptionPlain", ""),
                seniority=item.get("employmentType", "").lower(),
                posted_at=item.get("publishedAt", ""),
            )
        )
    return jobs


def ingest(json_path: Path, company_name: str = "FakeAshby") -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data, company_name)
