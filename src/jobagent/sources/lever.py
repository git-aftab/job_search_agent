import json
from pathlib import Path

from jobagent.models import Job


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
                description=item.get("description", ""),
                seniority=categories.get("commitment", "").lower(),
            )
        )
    return jobs


def ingest(json_path: Path, company_name: str = "FakeLeverCorp") -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data, company_name)
