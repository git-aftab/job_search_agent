from pathlib import Path

from jobagent.sources.remoteok import parse_response, ingest

SAMPLES = Path(__file__).parent.parent / "samples"


def test_parse_response():
    data = [
        {
            "company": "RemoteTech",
            "position": "Junior Backend Developer",
            "url": "https://remoteok.com/remote-jobs/1001",
            "location": "Remote",
            "description": "Node.js and MongoDB. Freshers welcome.",
            "date": "2026-12-10T00:00:00Z",
        }
    ]
    jobs = parse_response(data)
    assert len(jobs) == 1
    assert jobs[0].company == "RemoteTech"
    assert jobs[0].title == "Junior Backend Developer"
    assert jobs[0].source == "remoteok"


def test_ingest_sample():
    jobs = ingest(SAMPLES / "remoteok_jobs.json")
    assert len(jobs) == 2
    assert jobs[0].title == "Junior Backend Developer"


def test_parse_skips_invalid():
    data = [{"not_a_job": True}, "string_item"]
    jobs = parse_response(data)
    assert len(jobs) == 0
