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

def ingest_node(state: AgentState) -> dict:
    """Fetch jobs from all configured live sources."""
    jobs: list[Job] = []
    profile = state.get("profile")
    queries = profile.to_search_queries() if profile else SEARCH_QUERIES

    for query in queries:
        try:
            jobs.extend(remoteok.fetch(query))
        except Exception:
            pass

        try:
            jobs.extend(jsearch.fetch(query))
        except Exception:
            pass

    try:
        jobs.extend(remotive.fetch("software-dev"))
    except Exception:
        pass

    try:
        jobs.extend(arbeitnow.fetch())
    except Exception:
        pass

    try:
        jobs.extend(themuse.fetch(category="Engineering", level="Entry Level"))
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

    for job in passed:
        store.mark_passed_filter(job.url)

    new_passed = [j for j in state["new_jobs"] if any(p.url == j.url for p in passed)]
    dropped = len(all_jobs) - len(passed)
    msg = f"🏷️  {len(passed)} passed filters (dropped {dropped} from {len(all_jobs)} total)"
    print(msg)
    return {"filtered": new_passed, "logs": [msg]}


def score_node(state: AgentState) -> dict:
    """Score each job against the candidate profile."""
    profile = state.get("profile")
    profile_text = profile.to_candidate_profile() if profile else None
    scored = []
    for job in state["filtered"]:
        score, reason = score_job(job, profile_text)
        job.score = score
        job.score_reason = reason
        state["store"].update_score(job.url, score, reason)
        scored.append(job)
    msg = f"📊 Scored {len(scored)} jobs"
    print(msg)
    return {"scored": scored, "logs": [msg]}


def verify_node(state: AgentState) -> dict:
    """Check authenticity of scored jobs."""
    verified = []
    for job in state["scored"]:
        auth_score, red_flags = check_authenticity(job)
        job.authenticity_score = auth_score
        job.red_flags = red_flags
        state["store"].update_authenticity(job.url, auth_score, red_flags)
        verified.append(job)
    msg = f"✅ Verified {len(verified)} jobs"
    print(msg)
    return {"verified": verified, "logs": [msg]}


def notify_node(state: AgentState) -> dict:
    """Send Telegram notifications for worthy jobs."""
    worthy = [j for j in state["verified"] if j.score >= MIN_SCORE]
    notified = notify_jobs(worthy)
    for job in notified:
        state["store"].mark_notified(job.url)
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
