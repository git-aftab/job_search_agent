# Job Agent (Version 2)

Goal: find internship/fresher software jobs from live sources, score them
with an LLM, check company authenticity, and notify via Telegram.

## Hard rules
- NO real personal data in this environment: no real resume, name, email,
  phone, Gmail credentials, or Telegram token. Use fake/placeholder data.
- All secrets come from `.env` (gitignored). Keep `.env.example` updated.
- Commit after every working module. Push if the remote works.

## Stack
Python 3.11+, uv, SQLite, pytest, requests, LangChain, LangGraph, Pydantic.
LLM provider: Groq (ChatGroq, llama-3.3-70b-versatile) — swappable via config.

## Architecture

### Central Config
`src/jobagent/config.py` — single source of truth for all API URLs, LLM
settings, Telegram creds, company lists, search queries, candidate profile.
Loaded from `.env` via python-dotenv.

### LLM Layer
`src/jobagent/llm.py` — LangChain-based. `get_llm()` returns cached
BaseChatModel (ChatGroq by default). Two functions:
- `complete(prompt)` — plain text response
- `complete_structured(prompt, schema)` — returns validated Pydantic model

### Pipeline (LangGraph)
`src/jobagent/agent.py` — StateGraph with nodes:
  ingest_node → dedupe_node → filter_node → score_node → verify_node → notify_node

Entry point: `src/jobagent/run.py` — builds agent, invokes with store.

### Sources (9 total)
Live API scrapers in `src/jobagent/sources/`:
- remoteok.py    — RemoteOK public JSON API (no auth)
- remotive.py    — Remotive public JSON API (no auth)
- arbeitnow.py   — Arbeitnow public JSON API (no auth)
- themuse.py     — The Muse public JSON API (no auth)
- jsearch.py     — JSearch/RapidAPI: LinkedIn, Indeed, Glassdoor (needs key)
- greenhouse.py  — per-company board API (no auth) + local JSON parsing
- lever.py       — per-company board API (no auth) + local JSON parsing
- ashby.py       — per-company board API (no auth) + local JSON parsing
- gmail_alerts.py — local .eml file parser

Each source exposes: `fetch(...)` for live API, `parse_response(data)` for
testing, `ingest(path)` for local sample files.

### Scoring & Authenticity
- `scorer.py` — LLM structured output (ScoreResult: score 0-100, reason)
- `authenticity.py` — rule-based flags + LLM structured output (AuthenticityResult)
- Pydantic models in `models.py`: Job (dataclass), ScoreResult, AuthenticityResult

### Storage
`store.py` — SQLite, dedupe by (company, title, url). Tracks scores,
authenticity, notification status. Idempotent re-runs.

### Notifications
`notify.py` — Telegram bot API. Jobs with score >= MIN_SCORE get sent.

## Structure
```
src/jobagent/
  config.py, models.py, store.py, filters.py, llm.py,
  scorer.py, authenticity.py, notify.py, agent.py, run.py
  sources/ — remoteok, remotive, arbeitnow, themuse, jsearch,
             greenhouse, lever, ashby, gmail_alerts
tests/     — 64 tests, all mocked, no network calls
samples/   — fake .eml and JSON for each source
```

## Conventions
- All config in config.py, secrets in .env
- LangChain for LLM calls, LangGraph for pipeline orchestration
- Structured output via Pydantic (no manual JSON parsing from LLM)
- No network calls in tests — mock all HTTP and LLM calls
- Pipeline is idempotent (safe to re-run, no duplicate notifications)
- Each source has fetch() for live, parse_response() for testing

## Profile (fake, for dev)
Roles: backend/full-stack intern, fresher. Stack: Node, Express, MongoDB,
React, AI/ML integrations. Location: India or remote. Exclude: 3+ years
experience, paid training, registration fees.

## Status
- v1: complete (sample data, custom LLM, linear pipeline) — commit ddf61ab
- v2: complete (live scrapers, LangChain/LangGraph, central config) — commit 95bb77e
- 64 tests passing, 9 job sources, Groq as primary LLM provider
