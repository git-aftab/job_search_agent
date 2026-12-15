from pathlib import Path

from jobagent.agent import create_agent
from jobagent.config import DEFAULT_DB
from jobagent.profile import ProfileStore
from jobagent.store import JobStore


def run(db_path: Path | None = None) -> dict:
    """Run the full job agent pipeline via LangGraph."""
    path = db_path or DEFAULT_DB
    store = JobStore(path)
    profile_store = ProfileStore(path)
    profile = profile_store.load()
    profile_store.close()

    agent = create_agent()
    result = agent.invoke({
        "jobs": [],
        "store": store,
        "profile": profile,
        "logs": [],
    })

    store.close()
    return result


if __name__ == "__main__":
    run()
