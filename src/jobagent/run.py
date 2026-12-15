from pathlib import Path

from jobagent.agent import create_agent
from jobagent.config import DEFAULT_DB
from jobagent.store import JobStore


def run(db_path: Path | None = None) -> dict:
    """Run the full job agent pipeline via LangGraph."""
    store = JobStore(db_path or DEFAULT_DB)

    agent = create_agent()
    result = agent.invoke({"jobs": [], "store": store})

    store.close()
    return result


if __name__ == "__main__":
    run()
