from pathlib import Path

from jobagent.sources.remotive import parse_response, ingest

SAMPLES = Path(__file__).parent.parent / "samples"


def test_parse_response():
    data = {
        "jobs": [
            {
                "title": "Full Stack Intern",
                "company_name": "StartupXYZ",
                "url": "https://remotive.com/jobs/2001",
                "candidate_required_location": "Worldwide",
                "description": "React and Node.js intern.",
                "job_type": "internship",
                "publication_date": "2026-12-09",
            }
        ]
    }
    jobs = parse_response(data)
    assert len(jobs) == 1
    assert jobs[0].company == "StartupXYZ"
    assert jobs[0].source == "remotive"
    assert jobs[0].seniority == "internship"


def test_ingest_sample():
    jobs = ingest(SAMPLES / "remotive_jobs.json")
    assert len(jobs) == 2
