from pathlib import Path

from jobagent.sources.themuse import parse_response, ingest

SAMPLES = Path(__file__).parent.parent / "samples"


def test_parse_response():
    data = {
        "results": [
            {
                "name": "Software Engineering Intern",
                "company": {"name": "TechGiant"},
                "refs": {"landing_page": "https://themuse.com/jobs/4001"},
                "locations": [{"name": "Mumbai, India"}],
                "levels": [{"short_name": "entry"}],
                "contents": "React and Node.js intern.",
                "publication_date": "2026-12-07",
            }
        ]
    }
    jobs = parse_response(data)
    assert len(jobs) == 1
    assert jobs[0].company == "TechGiant"
    assert jobs[0].source == "themuse"
    assert jobs[0].seniority == "entry"
    assert "Mumbai" in jobs[0].location


def test_ingest_sample():
    jobs = ingest(SAMPLES / "themuse_jobs.json")
    assert len(jobs) == 2
