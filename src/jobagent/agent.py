from __future__ import annotations

from typing import Annotated, TypedDict

from langgraph.graph import END, StateGraph

from jobagent.authenticity import check_authenticity
from jobagent.config import (
    ASHBY_COMPANIES,
    GREENHOUSE_COMPANIES,
    LEVER_COMPANIES,
    MIN_SCORE,
    SEARCH_QUERIES,
)
from jobagent.filters import filter_jobs, filter_jobs_with_profile
from jobagent.models import Job
from jobagent.notify import notify_jobs
from jobagent.profile import UserProfile
from jobagent.scorer import score_job
from jobagent.sources import arbeitnow, ashby, greenhouse, jsearch, lever, remoteok, remotive, themuse
from jobagent.store import JobStore


def _merge_jobs(left: list[Job], right: list[Job]) -> list[Job]:
    return left + right


def _merge_logs(left: list[str], right: list[str]) -> list[str]:
    return left + right


class AgentState(TypedDict):
    jobs: Annotated[list[Job], _merge_jobs]
    new_jobs: list[Job]
    filtered: list[Job]
    scored: list[Job]
    verified: list[Job]
    notified: list[Job]
    store: JobStore
    profile: UserProfile | None
    logs: Annotated[list[str], _merge_logs]


# --- Graph nodes ---

_DISCIPLINE_REMOTIVE_CATEGORIES: dict[str, list[str]] = {
    "Software": ["software-dev"],
    "Data": ["data", "software-dev"],
    "Robotics": ["software-dev"],
    "Electronics": ["software-dev"],
}

_DISCIPLINE_MUSE_CATEGORIES: dict[str, list[str]] = {
    "Software": ["Engineering"],
    "Data": ["Data and Analytics", "Engineering"],
    "Mechanical": ["Engineering"],
    "Electrical": ["Engineering"],
    "Civil": ["Engineering"],
    "Chemical": ["Engineering", "Science and Engineering"],
    "Environmental": ["Engineering", "Science and Engineering"],
}


def ingest_node(state: AgentState) -> dict:
    """Fetch jobs from all configured live sources."""
    jobs: list[Job] = []
    profile = state.get("profile")
    queries = profile.to_search_queries() if profile else SEARCH_QUERIES
    discipline = profile.engineering_discipline if profile else "Software"

    for query in queries:
        try:
            jobs.extend(remoteok.fetch(query))
        except Exception:
            pass

        try:
            jobs.extend(jsearch.fetch(query))
        except Exception:
            pass

    remotive_cats = _DISCIPLINE_REMOTIVE_CATEGORIES.get(discipline, ["software-dev"])
    for cat in remotive_cats:
        try:
            jobs.extend(remotive.fetch(cat))
        except Exception:
            pass

    try:
        jobs.extend(arbeitnow.fetch())
    except Exception:
        pass

    muse_cats = _DISCIPLINE_MUSE_CATEGORIES.get(discipline, ["Engineering"])
    for cat in muse_cats:
        try:
            jobs.extend(themuse.fetch(category=cat, level="Entry Level"))
        except Exception:
            pass

    for company in GREENHOUSE_COMPANIES:
        try:
            jobs.extend(greenhouse.fetch_live(company))
        except Exception:
            pass

    for company in LEVER_COMPANIES:
        try:
            jobs.extend(lever.fetch_live(company))
        except Exception:
            pass

    for company in ASHBY_COMPANIES:
        try:
            jobs.extend(ashby.fetch_live(company))
        except Exception:
            pass

    msg = f"📥 Ingested {len(jobs)} jobs from all sources"
    print(msg)
    return {"jobs": jobs, "logs": [msg]}


def dedupe_node(state: AgentState) -> dict:
    """Deduplicate jobs against the store."""
    store = state["store"]
    new_jobs = []
    for job in state["jobs"]:
        if store.add(job):
            new_jobs.append(job)
    total = len(state["jobs"])
    msg = f"🔍 {len(new_jobs)} new jobs (skipped {total - len(new_jobs)} duplicates)"
    print(msg)
    return {"new_jobs": new_jobs, "logs": [msg]}


def filter_node(state: AgentState) -> dict:
    """Apply keyword/location/seniority filters on ALL stored jobs."""
    store = state["store"]
    profile = state.get("profile")

    all_jobs = store.get_all()
    store.clear_passed_filter()

    if profile:
        passed = filter_jobs_with_profile(all_jobs, profile)
    else:
        passed = filter_jobs(all_jobs)

    passed_urls = set()
    for job in passed:
        store.mark_passed_filter(job.url)
        passed_urls.add(job.url)

    dropped = len(all_jobs) - len(passed)
    msg = f"🏷️  {len(passed)} passed filters (dropped {dropped} from {len(all_jobs)} total)"
    print(msg)
    return {"filtered": passed, "logs": [msg]}


def score_node(state: AgentState) -> dict:
    """Score ALL pending jobs against the candidate profile."""
    store = state["store"]
    profile = state.get("profile")
    profile_text = profile.to_candidate_profile() if profile else None

    pending = store.get_pending_scoring()
    scored = []
    failed = 0
    for job in pending:
        store.set_eval_status(job.url, "processing")
        score, reason = score_job(job, profile_text)
        if reason.startswith("Scoring error:"):
            store.set_eval_status(job.url, "failed")
            failed += 1
        else:
            job.score = score
            job.score_reason = reason
            store.update_score(job.url, score, reason)
            store.set_eval_status(job.url, "completed")
            scored.append(job)

    msg = f"📊 Scored {len(scored)} jobs ({failed} failed, {len(pending)} pending)"
    print(msg)
    return {"scored": scored, "logs": [msg]}


def verify_node(state: AgentState) -> dict:
    """Check authenticity of ALL pending jobs (independent of scoring)."""
    store = state["store"]
    pending = store.get_pending_auth()
    verified = []
    failed = 0
    for job in pending:
        store.set_auth_status(job.url, "processing")
        try:
            auth_score, red_flags = check_authenticity(job)
            job.authenticity_score = auth_score
            job.red_flags = red_flags
            store.update_authenticity(job.url, auth_score, red_flags)
            store.set_auth_status(job.url, "completed")
            verified.append(job)
        except Exception:
            store.set_auth_status(job.url, "failed")
            failed += 1

    msg = f"✅ Verified {len(verified)} jobs ({failed} failed, {len(pending)} pending)"
    print(msg)
    return {"verified": verified, "logs": [msg]}


def notify_node(state: AgentState) -> dict:
    """Send Telegram notifications for completed, unnotified jobs above threshold."""
    store = state["store"]
    worthy = store.get_completed_unnotified(MIN_SCORE)
    notified = notify_jobs(worthy)
    for job in notified:
        store.mark_notified(job.url)
    msg = f"📨 Sent {len(notified)} notifications ({len(worthy)} scored >= {MIN_SCORE})"
    print(msg)
    return {"notified": notified, "logs": [msg]}


# --- Build the graph ---

def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("dedupe", dedupe_node)
    graph.add_node("filter", filter_node)
    graph.add_node("score", score_node)
    graph.add_node("verify", verify_node)
    graph.add_node("notify", notify_node)

    graph.set_entry_point("ingest")
    graph.add_edge("ingest", "dedupe")
    graph.add_edge("dedupe", "filter")
    graph.add_edge("filter", "score")
    graph.add_edge("score", "verify")
    graph.add_edge("verify", "notify")
    graph.add_edge("notify", END)

    return graph


def create_agent():
    """Compile and return the runnable agent."""
    graph = build_graph()
    return graph.compile()
