from jobagent.models import Job


def test_job_defaults():
    job = Job(company="Acme Corp", title="Backend Intern", url="https://acme.com/jobs/1", source="greenhouse")
    assert job.company == "Acme Corp"
    assert job.title == "Backend Intern"
    assert job.url == "https://acme.com/jobs/1"
    assert job.source == "greenhouse"
    assert job.score == 0
    assert job.red_flags == []
    assert job.notified is False
    assert job.created_at != ""


def test_job_full():
    job = Job(
        company="TestCo",
        title="Full Stack Intern",
        url="https://testco.com/j/2",
        source="lever",
        location="Remote",
        description="Build stuff",
        seniority="intern",
        score=85,
        score_reason="Good match",
        authenticity_score=90,
        red_flags=[],
    )
    assert job.location == "Remote"
    assert job.score == 85
    assert job.authenticity_score == 90
