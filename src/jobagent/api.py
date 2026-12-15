from __future__ import annotations

import threading
from dataclasses import asdict
from datetime import UTC, datetime
from io import BytesIO

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from jobagent.config import DEFAULT_DB, LLM_MODEL, LLM_PROVIDER, MIN_SCORE
from jobagent.profile import ProfileStore, UserProfile, parse_resume_text
from jobagent.store import JobStore

app = FastAPI(title="Job Agent API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pipeline state ---
_pipeline_lock = threading.Lock()
_pipeline_state = {
    "running": False,
    "logs": [],
    "last_run_at": None,
}


def _get_store() -> JobStore:
    return JobStore(DEFAULT_DB)


def _get_profile_store() -> ProfileStore:
    return ProfileStore(DEFAULT_DB)


# --- Profile endpoints ---

@app.get("/api/profile")
def get_profile():
    ps = _get_profile_store()
    profile = ps.load()
    ps.close()
    if profile is None:
        return {"profile": None}
    return {"profile": profile.model_dump()}


class ProfileUpdate(BaseModel):
    engineering_discipline: str = "Software"
    skills: list[str] = []
    roles: list[str] = []
    experience_level: str = "fresher"
    locations: list[str] = []
    exclude_keywords: list[str] = []


@app.post("/api/profile")
def save_profile(data: ProfileUpdate):
    profile = UserProfile(**data.model_dump())
    ps = _get_profile_store()
    ps.save(profile)
    ps.close()
    store = _get_store()
    store.reset_eval_status()
    store.close()
    return {"ok": True, "profile": profile.model_dump()}


@app.post("/api/profile/resume")
async def upload_resume(file: UploadFile = File(...)):
    from pypdf import PdfReader

    content = await file.read()
    reader = PdfReader(BytesIO(content))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    if not text.strip():
        return {"error": "Could not extract text from PDF"}

    try:
        profile = parse_resume_text(text)
        return {"profile": profile.model_dump()}
    except Exception as e:
        return {"error": f"Resume parsing failed: {e}"}


# --- Jobs endpoints ---

@app.get("/api/jobs")
def list_jobs(
    source: str | None = Query(None),
    min_score: int = Query(0),
    location: str | None = Query(None),
    sort_by: str = Query("score"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    store = _get_store()
    jobs, total = store.query_jobs(
        source=source,
        min_score=min_score,
        location=location,
        sort_by=sort_by,
        page=page,
        per_page=per_page,
    )
    store.close()
    return {
        "jobs": [asdict(j) for j in jobs],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@app.get("/api/jobs/stats")
def job_stats():
    store = _get_store()
    stats = store.get_stats()
    store.close()
    return stats


# --- Pipeline endpoints ---

@app.post("/api/run")
def trigger_run():
    with _pipeline_lock:
        if _pipeline_state["running"]:
            return {"ok": False, "error": "Pipeline already running"}
        _pipeline_state["running"] = True
        _pipeline_state["logs"] = ["Pipeline started..."]

    def _run_pipeline():
        from jobagent.run import run as run_pipeline
        try:
            result = run_pipeline()
            logs = result.get("logs", [])
            _pipeline_state["logs"].extend(logs)
            _pipeline_state["logs"].append("Pipeline completed.")
        except Exception as e:
            _pipeline_state["logs"].append(f"Pipeline error: {e}")
        finally:
            with _pipeline_lock:
                _pipeline_state["running"] = False
                _pipeline_state["last_run_at"] = datetime.now(UTC).isoformat()

    thread = threading.Thread(target=_run_pipeline, daemon=True)
    thread.start()
    return {"ok": True, "message": "Pipeline started"}


@app.get("/api/run/status")
def run_status():
    return {
        "running": _pipeline_state["running"],
        "logs": _pipeline_state["logs"],
        "last_run_at": _pipeline_state["last_run_at"],
    }


# --- Settings endpoints ---

@app.get("/api/settings")
def get_settings():
    from jobagent.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    return {
        "min_score": MIN_SCORE,
        "telegram_configured": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
        "llm_provider": LLM_PROVIDER,
        "llm_model": LLM_MODEL,
    }
