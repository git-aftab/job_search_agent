import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from jobagent.run import ingest, dedupe, run
from jobagent.store import JobStore

SAMPLES = Path(__file__).parent.parent / "samples"


def test_ingest_all_sources():
    jobs = ingest(SAMPLES)
    assert len(jobs) >= 6
    sources = {j.source for j in jobs}
    assert sources == {"gmail", "greenhouse", "lever", "ashby"}


def test_dedupe_skips_duplicates():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    store = JobStore(Path(tmp.name))
    jobs = ingest(SAMPLES)
    first_run = dedupe(jobs, store)
    second_run = dedupe(jobs, store)
    assert len(first_run) >= 6
    assert len(second_run) == 0
    store.close()


def test_full_pipeline_idempotent():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db_path = Path(tmp.name)

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    with patch("jobagent.notify.requests.post", return_value=mock_resp):
        result1 = run(SAMPLES, db_path)
        result2 = run(SAMPLES, db_path)

    assert len(result1) >= 1
    assert len(result2) == 0


def test_pipeline_scores_and_verifies():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    db_path = Path(tmp.name)

    mock_resp = MagicMock()
    mock_resp.status_code = 200

    with patch("jobagent.notify.requests.post", return_value=mock_resp):
        result = run(SAMPLES, db_path)

    for job in result:
        assert job.score >= 50
        assert job.score_reason != ""
        assert job.authenticity_score >= 0
