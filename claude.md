# Job Agent (Version 4)

Goal: AI-powered engineering career discovery platform for students and
recent graduates across ALL engineering disciplines. Finds entry-level/intern
jobs, scores them against the user's profile, checks authenticity, notifies
via Telegram.

## Hard rules
- NO real personal data in this environment: no real resume, name, email,
  phone, Gmail credentials, or Telegram token. Use fake/placeholder data.
- All secrets come from `.env` (gitignored). Keep `.env.example` updated.
- Commit after every working module. Push if the remote works.
- Do not copy or reuse files from /workshop (AWS-provided material).

## Stack
Python 3.12, uv, SQLite, pytest, requests, LangChain, LangGraph, Pydantic.
FastAPI (backend API), Next.js 14 + TailwindCSS (frontend).
LLM provider: Groq (ChatGroq, llama-3.3-70b-versatile) — swappable via config.

## Architecture

### Central Config
`src/jobagent/config.py` — API URLs, LLM settings, Telegram creds, company
lists, discipline-neutral search query fallbacks. Loaded from `.env`.

### User Profile
`src/jobagent/profile.py` — `UserProfile` Pydantic model with:
- `engineering_discipline` — one of 14 disciplines (Software, Mechanical,
  Electrical, Civil, Chemical, Aerospace, Biomedical, etc.)
- `skills`, `roles`, `experience_level`, `locations`, `exclude_keywords`
- `to_candidate_profile()` → LLM prompt text with discipline context
- `to_search_queries()` → discipline-aware search queries
- `to_filter_config()` → merges user skills with DISCIPLINE_KEYWORDS
- `DISCIPLINE_KEYWORDS` — per-discipline term lists for filtering
- `ProfileStore` — SQLite CRUD (single row, id=1)
- `parse_resume_text()` — LLM extracts discipline + skills from PDF text

### LLM Layer
`src/jobagent/llm.py` — LangChain-based. `get_llm()` returns cached
BaseChatModel. `complete(prompt)` for text, `complete_structured(prompt, schema)`
for Pydantic output. Supports Groq/OpenAI/Anthropic.

### Pipeline (LangGraph)
`src/jobagent/agent.py` — StateGraph with nodes:
  ingest_node → dedupe_node → filter_node → score_node → verify_node → notify_node

Key design decisions:
- **score_node** processes ALL jobs with `passed_filter=1 AND eval_status='pending'`
  from the store — not just newly ingested jobs. Profile changes reset eval_status
  so existing jobs get re-scored.
- **verify_node** processes ALL jobs with `passed_filter=1 AND auth_status='pending'`
  — independent of scoring (authenticity is about the job, not the candidate).
- **notify_node** queries store for `eval_status='completed' AND notified=0 AND
  score >= MIN_SCORE`.
- **filter_node** re-evaluates ALL stored jobs each run (clear_passed_filter + re-mark).
- **ingest_node** uses discipline-driven categories for Remotive and The Muse.

Entry point: `src/jobagent/run.py` — loads profile, builds agent, invokes.

### Evaluation Status
Jobs have two independent status tracks on the `jobs` table:
- `eval_status` (pending/processing/completed/failed) — candidate match scoring
- `auth_status` (pending/processing/completed/failed) — authenticity checking
- Profile save resets `eval_status` to 'pending' for re-evaluation
- `passed_filter` (0/1) — whether the job survived filtering

### Sources (9 total)
Live API scrapers in `src/jobagent/sources/`:
- remoteok.py, remotive.py, arbeitnow.py, themuse.py — public JSON APIs
- jsearch.py — JSearch/RapidAPI (LinkedIn, Indeed, Glassdoor)
- greenhouse.py, lever.py, ashby.py — per-company board APIs
- gmail_alerts.py — local .eml file parser

### Filtering
`src/jobagent/filters.py` — strict entry-level enforcement:
- EXCLUDE_TITLE_PATTERNS blocks Senior/Lead/Manager/Principal/Staff/Director/etc.
- ENTRY_LEVEL_KEYWORDS: intern, fresher, junior, entry level, graduate, etc.
- Profile-driven: discipline keywords + user skills + location + exclude patterns
- Experience year exclusion (3+ years for freshers, 4+ for 1-2 years)

### Scoring & Authenticity
- `scorer.py` — LLM structured output with discipline context in prompt
- `authenticity.py` — rule-based + LLM, independent of candidate matching
- Pydantic models in `models.py`: Job, ScoreResult, AuthenticityResult

### Storage
`store.py` — SQLite with eval_status/auth_status/passed_filter columns.
Dedup by (company, title, url). Status-based queries for pipeline nodes.
Thread-safe pipeline lock in api.py.

### API
`src/jobagent/api.py` — FastAPI with CORS:
- GET/POST /api/profile — CRUD (save resets eval_status)
- POST /api/profile/resume — PDF upload + LLM extraction
- GET /api/jobs — paginated, only passed_filter=1 jobs
- GET /api/jobs/stats — counts only filtered jobs
- POST /api/run — pipeline trigger with thread lock
- GET /api/run/status — running/logs/last_run_at
- GET /api/settings — config display

### Frontend
Next.js 14 + TailwindCSS in `frontend/`:
- Dashboard (`/`) — stats, job cards, filters, pagination
- Profile (`/profile`) — discipline selector (TODO), skills, roles, locations,
  resume upload
- Settings (`/settings`) — pipeline trigger, live logs, config display

## Structure
```
src/jobagent/
  config.py, models.py, store.py, filters.py, llm.py, profile.py,
  scorer.py, authenticity.py, notify.py, api.py, agent.py, run.py
  sources/ — remoteok, remotive, arbeitnow, themuse, jsearch,
             greenhouse, lever, ashby, gmail_alerts
frontend/src/ — app/(page, profile, settings), components, lib/api.ts
tests/     — 94 tests, all mocked, no network calls
samples/   — fake .eml and JSON for each source
```

## Conventions
- All config in config.py, secrets in .env
- LangChain for LLM calls, LangGraph for pipeline orchestration
- Structured output via Pydantic (no manual JSON parsing from LLM)
- No network calls in tests — mock all HTTP and LLM calls
- Pipeline is idempotent (safe to re-run, no duplicate notifications)
- eval_status/auth_status for explicit evaluation tracking (never use score=0)
- Profile changes trigger re-evaluation of existing jobs
- Authenticity is independent of candidate matching

## Status
- v1: complete (sample data, custom LLM, linear pipeline) — commit ddf61ab
- v2: complete (live scrapers, LangChain/LangGraph, central config) — commit 95bb77e
- v3: complete (FastAPI + Next.js frontend, dynamic profiles) — commit 5c640b7
- v3.1: filtering fix (seniority exclusion, passed_filter) — commit 9d8b13f
- v4: eval/auth status, pipeline lock, discipline support — commit 8247490
- 94 tests passing, 9 job sources, 14 engineering disciplines
- Frontend discipline selector pending (backend ready)
