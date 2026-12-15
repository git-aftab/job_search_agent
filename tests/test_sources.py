import json
from pathlib import Path

from jobagent.sources import gmail_alerts, greenhouse, lever, ashby

SAMPLES = Path(__file__).parent.parent / "samples"


def test_gmail_parse_eml():
    jobs = gmail_alerts.parse_eml(SAMPLES / "job_alert.eml")
    assert len(jobs) == 2
    assert jobs[0].company == "TechStartup India"
    assert jobs[0].title == "Backend Intern"
    assert jobs[0].source == "gmail"
    assert "Bangalore" in jobs[0].location
    assert jobs[1].title == "Full Stack Developer"


def test_gmail_ingest():
    jobs = gmail_alerts.ingest(SAMPLES)
    assert len(jobs) >= 2


def test_greenhouse_parse():
    data = json.loads((SAMPLES / "greenhouse_jobs.json").read_text())
    jobs = greenhouse.parse_response(data, "FakeCorp")
    assert len(jobs) == 2
    assert jobs[0].title == "Software Engineering Intern"
    assert jobs[0].source == "greenhouse"
    assert "Mumbai" in jobs[0].location
    assert jobs[0].seniority == "intern"
    assert jobs[1].title == "Senior Backend Engineer"


def test_greenhouse_ingest():
    jobs = greenhouse.ingest(SAMPLES / "greenhouse_jobs.json")
    assert len(jobs) == 2


def test_lever_parse():
    data = json.loads((SAMPLES / "lever_jobs.json").read_text())
    jobs = lever.parse_response(data, "FakeLeverCorp")
    assert len(jobs) == 2
    assert jobs[0].title == "Junior Full Stack Developer"
    assert jobs[0].source == "lever"
    assert "Hyderabad" in jobs[0].location


def test_lever_ingest():
    jobs = lever.ingest(SAMPLES / "lever_jobs.json")
    assert len(jobs) == 2


def test_ashby_parse():
    data = json.loads((SAMPLES / "ashby_jobs.json").read_text())
    jobs = ashby.parse_response(data, "FakeAshby")
    assert len(jobs) == 2
    assert jobs[0].title == "Backend Intern"
    assert jobs[0].source == "ashby"
    assert "Delhi" in jobs[0].location
    assert jobs[0].seniority == "intern"


def test_ashby_ingest():
    jobs = ashby.ingest(SAMPLES / "ashby_jobs.json")
    assert len(jobs) == 2
