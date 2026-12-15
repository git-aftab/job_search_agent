import json
from pathlib import Path

from jobagent.models import Job


def parse_response(data: dict, company_name: str = "") -> list[Job]:
    jobs = []
    for item in data.get("jobs", []):
        seniority = ""
        for meta in item.get("metadata", []):
            if meta.get("name") == "Employment Type":
                seniority = meta["value"].lower()

        description = item.get("content", "")
        description = description.replace("<p>", "").replace("</p>", " ").strip()

        jobs.append(
            Job(
                company=company_name or "Unknown",
                title=item["title"],
                url=item["absolute_url"],
                source="greenhouse",
                location=item.get("location", {}).get("name", ""),
                description=description,
                seniority=seniority,
                posted_at=item.get("updated_at", ""),
            )
        )
    return jobs


def ingest(json_path: Path, company_name: str = "FakeCorp") -> list[Job]:
    data = json.loads(json_path.read_text())
    return parse_response(data, company_name)
