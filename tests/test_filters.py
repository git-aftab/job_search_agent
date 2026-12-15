from jobagent.models import Job
from jobagent.filters import passes_filter, filter_jobs


def _job(**kw) -> Job:
    defaults = dict(company="Co", title="Dev", url="https://x.com/1", source="test")
    defaults.update(kw)
    return Job(**defaults)


def test_intern_passes():
    job = _job(title="Backend Intern", location="Bangalore, India", description="Node.js Express MongoDB")
    assert passes_filter(job) is True


def test_senior_excluded():
    job = _job(title="Senior Backend Engineer", description="5+ years experience required", location="Mumbai, India")
    assert passes_filter(job) is False


def test_paid_training_excluded():
    job = _job(title="Trainee Developer", description="Paid training program, registration fee INR 5000", location="Delhi, India")
    assert passes_filter(job) is False


def test_remote_fresher_passes():
    job = _job(title="Junior Full Stack Developer", location="Remote", description="Freshers welcome React Node.js")
    assert passes_filter(job) is True


def test_unrelated_location_excluded():
    job = _job(title="Intern", location="Tokyo, Japan", description="React developer")
    assert passes_filter(job) is False


def test_no_keywords_excluded():
    job = _job(title="Marketing Manager", location="Mumbai, India", description="Lead marketing campaigns for B2B SaaS")
    assert passes_filter(job) is False


def test_filter_jobs_list():
    jobs = [
        _job(title="Backend Intern", location="Bangalore, India", description="Node.js"),
        _job(title="Senior Engineer", description="5+ years", location="Mumbai, India"),
        _job(title="Junior React Dev", location="Remote", description="React frontend fresher"),
    ]
    result = filter_jobs(jobs)
    assert len(result) == 2
    assert result[0].title == "Backend Intern"
    assert result[1].title == "Junior React Dev"
