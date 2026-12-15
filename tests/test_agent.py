import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

from jobagent.agent import build_graph, create_agent, ingest_node, dedupe_node, filter_node, score_node, verify_node
from jobagent.models import Job, ScoreResult, AuthenticityResult
from jobagent.store import JobStore


def _make_store() -> JobStore:
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    return JobStore(Path(tmp.name))


def _mock_jobs() -> list[Job]:
    return [
        Job(company="TestCo", title="Backend Intern", url="https://test.com/1", source="remoteok",
            location="Remote", description="Node.js Express MongoDB. Freshers welcome."),
        Job(company="OtherCo", title="Senior Architect", url="https://test.com/2", source="remoteok",
            location="Remote", description="10+ years distributed systems experience required."),
    ]


def test_build_graph():
    graph = build_graph()
    assert graph is not None


def test_create_agent():
    agent = create_agent()
    assert agent is not None


def test_dedupe_node_filters_duplicates():
    store = _make_store()
    jobs = _mock_jobs()
    store.add(jobs[0])
    state = {"jobs": jobs, "store": store}
    result = dedupe_node(state)
    assert len(result["new_jobs"]) == 1
    assert result["new_jobs"][0].title == "Senior Architect"
    store.close()


def test_filter_node():
    store = _make_store()
    jobs = _mock_jobs()
    for job in jobs:
        store.add(job)
    state = {"new_jobs": jobs, "store": store, "profile": None}
    result = filter_node(state)
    assert len(result["filtered"]) == 1
    assert result["filtered"][0].title == "Backend Intern"
    store.close()


def test_ingest_node_with_mocked_sources():
    mock_jobs = _mock_jobs()
    with patch("jobagent.agent.remoteok.fetch", return_value=mock_jobs), \
         patch("jobagent.agent.remotive.fetch", return_value=[]), \
         patch("jobagent.agent.arbeitnow.fetch", return_value=[]), \
         patch("jobagent.agent.themuse.fetch", return_value=[]), \
         patch("jobagent.agent.jsearch.fetch", return_value=[]), \
         patch("jobagent.agent.greenhouse.fetch_live", return_value=[]), \
         patch("jobagent.agent.lever.fetch_live", return_value=[]), \
         patch("jobagent.agent.ashby.fetch_live", return_value=[]):
        state = {}
        result = ingest_node(state)
        assert len(result["jobs"]) >= 2


def test_score_node_processes_pending():
    store = _make_store()
    job = Job(company="TestCo", title="Backend Intern", url="https://test.com/1", source="remoteok",
              location="Remote", description="Node.js Express MongoDB. Freshers welcome.")
    store.add(job)
    store.mark_passed_filter(job.url)
    mock_score = ScoreResult(score=75, reason="Good match")

    with patch("jobagent.scorer.complete_structured", return_value=mock_score):
        state = {"store": store, "profile": None}
        result = score_node(state)

    assert len(result["scored"]) == 1
    assert result["scored"][0].score == 75
    updated = store.get_all()
    assert updated[0].score == 75
    store.close()


def test_score_node_skips_completed():
    store = _make_store()
    job = Job(company="TestCo", title="Backend Intern", url="https://test.com/1", source="remoteok",
              location="Remote", description="Node.js")
    store.add(job)
    store.mark_passed_filter(job.url)
    store.set_eval_status(job.url, "completed")
    store.update_score(job.url, 80, "Already scored")

    with patch("jobagent.scorer.complete_structured") as mock_llm:
        state = {"store": store, "profile": None}
        result = score_node(state)

    mock_llm.assert_not_called()
    assert len(result["scored"]) == 0
    store.close()


def test_verify_node_processes_pending():
    store = _make_store()
    job = Job(company="TestCo", title="Backend Intern", url="https://test.com/1", source="remoteok",
              location="Remote", description="Node.js")
    store.add(job)
    store.mark_passed_filter(job.url)
    mock_auth = AuthenticityResult(authenticity_score=90, red_flags=[])

    with patch("jobagent.authenticity.complete_structured", return_value=mock_auth):
        state = {"store": store}
        result = verify_node(state)

    assert len(result["verified"]) == 1
    assert result["verified"][0].authenticity_score == 90
    store.close()


def test_full_agent_mocked():
    store = _make_store()

    mock_jobs = [
        Job(company="TestCo", title="Backend Intern", url="https://test.com/1", source="remoteok",
            location="Bangalore, India", description="Node.js Express MongoDB. Freshers welcome."),
    ]
    mock_score = ScoreResult(score=80, reason="Good match")
    mock_auth = AuthenticityResult(authenticity_score=90, red_flags=[])
    mock_tg = MagicMock()
    mock_tg.status_code = 200

    with patch("jobagent.agent.remoteok.fetch", return_value=mock_jobs), \
         patch("jobagent.agent.remotive.fetch", return_value=[]), \
         patch("jobagent.agent.arbeitnow.fetch", return_value=[]), \
         patch("jobagent.agent.themuse.fetch", return_value=[]), \
         patch("jobagent.agent.jsearch.fetch", return_value=[]), \
         patch("jobagent.agent.greenhouse.fetch_live", return_value=[]), \
         patch("jobagent.agent.lever.fetch_live", return_value=[]), \
         patch("jobagent.agent.ashby.fetch_live", return_value=[]), \
         patch("jobagent.scorer.complete_structured", return_value=mock_score), \
         patch("jobagent.authenticity.complete_structured", return_value=mock_auth), \
         patch("jobagent.notify.TELEGRAM_BOT_TOKEN", "fake"), \
         patch("jobagent.notify.TELEGRAM_CHAT_ID", "fake"), \
         patch("jobagent.notify.requests.post", return_value=mock_tg):
        agent = create_agent()
        result = agent.invoke({"jobs": [], "store": store, "profile": None, "logs": []})

    assert len(result["notified"]) == 1
    assert result["notified"][0].score == 80
    store.close()
