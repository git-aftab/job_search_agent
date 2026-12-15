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
from jobagent.filters import filter_jobs
from jobagent.models import Job
from jobagent.notify import notify_jobs
from jobagent.scorer import score_job
from jobagent.sources import arbeitnow, ashby, greenhouse, jsearch, lever, remoteok, remotive, themuse
from jobagent.store import JobStore


def _merge_jobs(left: list[Job], right: list[Job]) -> list[Job]:
    return left + right


class AgentState(TypedDict):
    jobs: Annotated[list[Job], _merge_jobs]
    new_jobs: list[Job]
    filtered: list[Job]
    scored: list[Job]
    verified: list[Job]
    notified: list[Job]
    store: JobStore


# --- Graph nodes ---

def ingest_node(state: AgentState) -> dict:
    """Fetch jobs from all configured live sources."""
    jobs: list[Job] = []

    for query in SEARCH_QUERIES:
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

    print(f"📥 Ingested {len(jobs)} jobs from all sources")
    return {"jobs": jobs}


def dedupe_node(state: AgentState) -> dict:
    """Deduplicate jobs against the store."""
    store = state["store"]
    new_jobs = []
    for job in state["jobs"]:
        if store.add(job):
            new_jobs.append(job)
    total = len(state["jobs"])
    print(f"🔍 {len(new_jobs)} new jobs (skipped {total - len(new_jobs)} duplicates)")
    return {"new_jobs": new_jobs}


def filter_node(state: AgentState) -> dict:
    """Apply keyword/location/seniority filters."""
    filtered = filter_jobs(state["new_jobs"])
    dropped = len(state["new_jobs"]) - len(filtered)
    print(f"🏷️  {len(filtered)} passed filters (dropped {dropped})")
    return {"filtered": filtered}


def score_node(state: AgentState) -> dict:
    """Score each job against the candidate profile."""
    scored = []
    for job in state["filtered"]:
        score, reason = score_job(job)
        job.score = score
        job.score_reason = reason
        state["store"].update_score(job.url, score, reason)
        scored.append(job)
    print(f"📊 Scored {len(scored)} jobs")
    return {"scored": scored}


def verify_node(state: AgentState) -> dict:
    """Check authenticity of scored jobs."""
    verified = []
    for job in state["scored"]:
        auth_score, red_flags = check_authenticity(job)
        job.authenticity_score = auth_score
        job.red_flags = red_flags
        state["store"].update_authenticity(job.url, auth_score, red_flags)
        verified.append(job)
    print(f"✅ Verified {len(verified)} jobs")
    return {"verified": verified}


def notify_node(state: AgentState) -> dict:
    """Send Telegram notifications for worthy jobs."""
    worthy = [j for j in state["verified"] if j.score >= MIN_SCORE]
    notified = notify_jobs(worthy)
    for job in notified:
        state["store"].mark_notified(job.url)
    print(f"📨 Sent {len(notified)} notifications ({len(worthy)} scored >= {MIN_SCORE})")
    return {"notified": notified}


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
