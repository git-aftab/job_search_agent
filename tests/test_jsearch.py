from pathlib import Path

from jobagent.sources.jsearch import parse_response, ingest

SAMPLES = Path(__file__).parent.parent / "samples"


def test_parse_response():
    data = {
        "data": [
            {
                "job_title": "Backend Developer Intern",
                "employer_name": "IndianTechCo",
                "job_apply_link": "https://linkedin.com/jobs/view/5001",
                "job_city": "Bangalore",
                "job_country": "India",
                "job_description": "Node.js, Express, MongoDB. 0-1 years.",
                "job_employment_type": "INTERN",
                "job_posted_at_datetime_utc": "2026-12-12T00:00:00Z",
            }
        ]
    }
    jobs = parse_response(data)
    assert len(jobs) == 1
    assert jobs[0].company == "IndianTechCo"
    assert jobs[0].source == "jsearch"
    assert "Bangalore" in jobs[0].location


def test_ingest_sample():
    jobs = ingest(SAMPLES / "jsearch_jobs.json")
    assert len(jobs) == 2
