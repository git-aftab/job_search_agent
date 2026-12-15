import email
import re
from pathlib import Path

from jobagent.models import Job


def parse_eml(path: Path) -> list[Job]:
    raw = path.read_text()
    msg = email.message_from_string(raw)

    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                break
    else:
        body = msg.get_payload(decode=True).decode("utf-8", errors="replace")

    return _extract_jobs(body)


def _extract_jobs(html: str) -> list[Job]:
    jobs = []
    blocks = re.split(r'<div[^>]*class="job"[^>]*>', html)
    for block in blocks[1:]:
        title_match = re.search(r"<h3>(.*?)</h3>", block, re.DOTALL)
        location_match = re.search(r"Location:\s*(.*?)</p>", block, re.DOTALL)
        url_match = re.search(r'href="(https?://[^"]+)"', block)
        desc_match = re.search(r"<p>(?!Location:)(.*?)</p>", block, re.DOTALL)

        if not title_match or not url_match:
            continue

        raw_title = re.sub(r"<[^>]+>", "", title_match.group(1)).strip()

        company = ""
        title = raw_title
        if " at " in raw_title:
            title, company = raw_title.rsplit(" at ", 1)

        jobs.append(
            Job(
                company=company.strip(),
                title=title.strip(),
                url=url_match.group(1),
                source="gmail",
                location=location_match.group(1).strip() if location_match else "",
                description=re.sub(r"<[^>]+>", "", desc_match.group(1)).strip() if desc_match else "",
            )
        )
    return jobs


def ingest(eml_dir: Path) -> list[Job]:
    jobs = []
    for eml_file in sorted(eml_dir.glob("*.eml")):
        jobs.extend(parse_eml(eml_file))
    return jobs
