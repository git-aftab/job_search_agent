from pathlib import Path

from jobagent.sources.arbeitnow import parse_response, ingest

SAMPLES = Path(__file__).parent.parent / "samples"


def test_parse_response():
    data = {
        "data": [
            {
                "title": "Junior React Developer",
                "company_name": "WebAgency",
                "url": "https://arbeitnow.com/jobs/3001",
                "location": "Remote, India",
                "description": "Entry-level React developer.",
                "created_at": "2026-12-08",
            }
        ]
    }
    jobs = parse_response(data)
    assert len(jobs) == 1
    assert jobs[0].company == "WebAgency"
    assert jobs[0].source == "arbeitnow"


def test_ingest_sample():
    jobs = ingest(SAMPLES / "arbeitnow_jobs.json")
    assert len(jobs) == 2
