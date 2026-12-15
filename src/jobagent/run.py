from pathlib import Path

from jobagent.authenticity import check_authenticity
from jobagent.filters import filter_jobs
from jobagent.models import Job
from jobagent.notify import notify_jobs
from jobagent.scorer import score_job
from jobagent.sources import ashby, greenhouse, gmail_alerts, lever
from jobagent.store import JobStore

SAMPLES_DIR = Path(__file__).parent.parent.parent / "samples"
MIN_SCORE = 50


def ingest(samples_dir: Path = SAMPLES_DIR) -> list[Job]:
    jobs: list[Job] = []
    eml_dir = samples_dir
    if any(eml_dir.glob("*.eml")):
        jobs.extend(gmail_alerts.ingest(eml_dir))

    gh_path = samples_dir / "greenhouse_jobs.json"
    if gh_path.exists():
        jobs.extend(greenhouse.ingest(gh_path))

    lever_path = samples_dir / "lever_jobs.json"
    if lever_path.exists():
        jobs.extend(lever.ingest(lever_path))

    ashby_path = samples_dir / "ashby_jobs.json"
    if ashby_path.exists():
        jobs.extend(ashby.ingest(ashby_path))

    return jobs


def dedupe(jobs: list[Job], store: JobStore) -> list[Job]:
    new_jobs = []
    for job in jobs:
        if store.add(job):
            new_jobs.append(job)
    return new_jobs


def score_all(jobs: list[Job], store: JobStore) -> list[Job]:
    for job in jobs:
        score, reason = score_job(job)
        job.score = score
        job.score_reason = reason
        store.update_score(job.url, score, reason)
    return jobs


def verify_all(jobs: list[Job], store: JobStore) -> list[Job]:
    for job in jobs:
        auth_score, red_flags = check_authenticity(job)
        job.authenticity_score = auth_score
        job.red_flags = red_flags
        store.update_authenticity(job.url, auth_score, red_flags)
    return jobs


def run(samples_dir: Path = SAMPLES_DIR, db_path: Path | None = None) -> list[Job]:
    store = JobStore(db_path) if db_path else JobStore()

    print("📥 Ingesting jobs...")
    all_jobs = ingest(samples_dir)
    print(f"   Found {len(all_jobs)} jobs from all sources")

    print("🔍 Deduplicating...")
    new_jobs = dedupe(all_jobs, store)
    print(f"   {len(new_jobs)} new jobs (skipped {len(all_jobs) - len(new_jobs)} duplicates)")

    print("🏷️  Filtering...")
    filtered = filter_jobs(new_jobs)
    print(f"   {len(filtered)} jobs passed filters (dropped {len(new_jobs) - len(filtered)})")

    print("📊 Scoring...")
    scored = score_all(filtered, store)

    print("✅ Verifying authenticity...")
    verified = verify_all(scored, store)

    worthy = [j for j in verified if j.score >= MIN_SCORE]
    print(f"   {len(worthy)} jobs scored >= {MIN_SCORE}")

    print("📨 Notifying...")
    notified = notify_jobs(worthy)
    for job in notified:
        store.mark_notified(job.url)
    print(f"   Sent {len(notified)} notifications")

    store.close()
    return worthy


if __name__ == "__main__":
    run()
