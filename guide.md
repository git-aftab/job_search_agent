# Job Agent — Project Study Guide

A walkthrough of how this project works, where to start reading, and how every piece connects.

## What This Project Does

Job Agent is an AI-powered pipeline that:

1. **Scrapes** entry-level/intern engineering jobs from 9 live sources
2. **Deduplicates** them against a local SQLite database
3. **Filters** out senior roles, irrelevant disciplines, and scam patterns
4. **Scores** each job against the user's profile using an LLM (Groq/Llama 3.3)
5. **Checks authenticity** using rules + LLM to flag scams
6. **Notifies** the user via Telegram for high-scoring matches
7. **Displays** everything in a web dashboard (Next.js + FastAPI)

It supports 14 engineering disciplines (Software, Mechanical, Electrical, Civil, etc.) — not just software.

---

## System Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (Next.js :3000)"]
        Dashboard["/ Dashboard"]
        Profile["/profile Setup"]
        Settings["/settings Pipeline"]
    end

    subgraph API["Backend API (FastAPI :8000)"]
        ProfileAPI["POST /api/profile"]
        JobsAPI["GET /api/jobs"]
        RunAPI["POST /api/run"]
        ResumeAPI["POST /api/profile/resume"]
    end

    subgraph Pipeline["LangGraph Pipeline"]
        Ingest["ingest_node"]
        Dedupe["dedupe_node"]
        Filter["filter_node"]
        Score["score_node"]
        Verify["verify_node"]
        Notify["notify_node"]
    end

    subgraph Sources["Job Sources (9)"]
        RemoteOK
        Remotive
        Arbeitnow
        TheMuse["The Muse"]
        JSearch["JSearch (LinkedIn/Indeed)"]
        Greenhouse
        Lever
        Ashby
        Gmail["Gmail .eml"]
    end

    subgraph External["External Services"]
        LLM["Groq LLM (Llama 3.3)"]
        Telegram["Telegram Bot API"]
    end

    DB[(SQLite DB)]

    Dashboard --> JobsAPI
    Profile --> ProfileAPI
    Profile --> ResumeAPI
    Settings --> RunAPI

    RunAPI --> Ingest
    Ingest --> Dedupe
    Dedupe --> Filter
    Filter --> Score
    Score --> Verify
    Verify --> Notify

    Ingest --> Sources
    Dedupe --> DB
    Filter --> DB
    Score --> LLM
    Score --> DB
    Verify --> LLM
    Verify --> DB
    Notify --> Telegram
    Notify --> DB
    JobsAPI --> DB
    ProfileAPI --> DB
    ResumeAPI --> LLM
```

---

## Where to Start Reading

Read the files in this order. Each builds on the previous one.

### Layer 1: Data Model (start here)

| File | What it defines | Key concepts |
|------|----------------|--------------|
| `src/jobagent/models.py` | `Job` dataclass, `ScoreResult`, `AuthenticityResult` | The core data shape everything else revolves around |
| `src/jobagent/config.py` | All constants, API URLs, env vars | Single `.env` file configures the whole system |

**`models.py` is 35 lines.** It defines three things:

```
Job (dataclass)         — what a scraped job looks like
ScoreResult (Pydantic)  — LLM output: {score: 0-100, reason: "..."}
AuthenticityResult      — LLM output: {authenticity_score, red_flags}
```

### Layer 2: Storage

| File | What it does |
|------|-------------|
| `src/jobagent/store.py` | SQLite CRUD — add, dedup, query, status tracking |
| `src/jobagent/profile.py` | User profile model + discipline keywords + resume parsing |

### Layer 3: Processing Modules

| File | What it does |
|------|-------------|
| `src/jobagent/llm.py` | LangChain wrapper — text completion + structured output |
| `src/jobagent/filters.py` | Hard filters — seniority exclusion, keywords, locations |
| `src/jobagent/scorer.py` | LLM scores job vs. candidate profile (0-100) |
| `src/jobagent/authenticity.py` | Rule-based flags + LLM scam detection |
| `src/jobagent/notify.py` | Formats and sends Telegram messages |

### Layer 4: Sources

| File | Source | Auth |
|------|--------|------|
| `src/jobagent/sources/remoteok.py` | RemoteOK API | None |
| `src/jobagent/sources/remotive.py` | Remotive API | None |
| `src/jobagent/sources/arbeitnow.py` | Arbeitnow API | None |
| `src/jobagent/sources/themuse.py` | The Muse API | None |
| `src/jobagent/sources/jsearch.py` | JSearch/RapidAPI | API key |
| `src/jobagent/sources/greenhouse.py` | Greenhouse boards | None |
| `src/jobagent/sources/lever.py` | Lever boards | None |
| `src/jobagent/sources/ashby.py` | Ashby boards | None |
| `src/jobagent/sources/gmail_alerts.py` | Local .eml files | None |

Every source follows the same pattern:
```python
def fetch(query) -> list[Job]:       # live API call
def parse_response(data) -> list[Job]: # parse raw JSON into Jobs
def ingest(path) -> list[Job]:        # parse local sample file
```

### Layer 5: Orchestration

| File | What it does |
|------|-------------|
| `src/jobagent/agent.py` | LangGraph StateGraph — wires all nodes together |
| `src/jobagent/run.py` | Entry point — loads profile, creates agent, invokes |

### Layer 6: API + Frontend

| File | What it does |
|------|-------------|
| `src/jobagent/api.py` | FastAPI REST endpoints |
| `frontend/src/lib/api.ts` | TypeScript API client |
| `frontend/src/app/page.tsx` | Dashboard page |
| `frontend/src/app/profile/page.tsx` | Profile setup form |
| `frontend/src/app/settings/page.tsx` | Pipeline trigger + logs |

---

## The Pipeline in Detail

This is the heart of the project. When you click "Run Pipeline" in the UI (or run `python -m jobagent.run`), here's exactly what happens:

```mermaid
flowchart TD
    Start([Pipeline Start]) --> LoadProfile["Load UserProfile from SQLite"]
    LoadProfile --> BuildAgent["Build LangGraph StateGraph"]
    BuildAgent --> Ingest

    subgraph Ingest["1. INGEST"]
        I1["Generate search queries from profile"]
        I2["Fetch from RemoteOK, JSearch per query"]
        I3["Fetch from Remotive (discipline category)"]
        I4["Fetch from Arbeitnow (all jobs)"]
        I5["Fetch from The Muse (discipline category)"]
        I6["Fetch from Greenhouse/Lever/Ashby (per company)"]
        I1 --> I2 --> I3 --> I4 --> I5 --> I6
    end

    Ingest --> Dedupe

    subgraph Dedupe["2. DEDUPE"]
        D1["For each job: try INSERT into SQLite"]
        D2["UNIQUE(company, title, url) catches duplicates"]
        D3["New jobs added with eval_status='pending'"]
        D1 --> D2 --> D3
    end

    Dedupe --> Filter

    subgraph Filter["3. FILTER (runs on ALL stored jobs)"]
        F1["Clear passed_filter on all jobs"]
        F2["Load ALL jobs from DB"]
        F3{"Is title senior/lead/manager/etc?"}
        F3 -->|Yes| F4["REJECT"]
        F3 -->|No| F5{"Has 3+ years requirement?"}
        F5 -->|Yes| F4
        F5 -->|No| F6{"Has entry-level keyword OR discipline skill?"}
        F6 -->|No| F4
        F6 -->|Yes| F7{"Location matches profile?"}
        F7 -->|No| F4
        F7 -->|Yes| F8["Mark passed_filter = 1"]
    end

    Filter --> Score

    subgraph Score["4. SCORE (all pending, not just new)"]
        S1["Query: passed_filter=1 AND eval_status='pending'"]
        S2["Set eval_status = 'processing'"]
        S3["Send to LLM with candidate profile context"]
        S4["LLM returns ScoreResult {score, reason}"]
        S5["Save score + set eval_status = 'completed'"]
        S1 --> S2 --> S3 --> S4 --> S5
    end

    Score --> Verify

    subgraph Verify["5. VERIFY (independent of scoring)"]
        V1["Query: passed_filter=1 AND auth_status='pending'"]
        V2["Rule-based: check for fees, WhatsApp-only, free-mail"]
        V3["LLM-based: deeper scam pattern analysis"]
        V4["Each red flag = -15 points from auth score"]
        V5["Save auth_score + set auth_status = 'completed'"]
        V1 --> V2 --> V3 --> V4 --> V5
    end

    Verify --> NotifyStep

    subgraph NotifyStep["6. NOTIFY"]
        N1["Query: eval_status='completed' AND notified=0 AND score >= 50"]
        N2["Format Telegram message with scores + flags"]
        N3["Send via Telegram Bot API"]
        N4["Mark notified = 1"]
        N1 --> N2 --> N3 --> N4
    end

    NotifyStep --> Done([Pipeline Complete])
```

---

## Evaluation Status Lifecycle

Jobs go through two independent status tracks. This is how a job moves through the system:

```mermaid
stateDiagram-v2
    direction LR

    state "Match Scoring (eval_status)" as eval {
        [*] --> pending: Job added to DB
        pending --> processing: score_node picks it up
        processing --> completed: LLM returns score
        processing --> failed: LLM error
        completed --> pending: Profile changed
    }

    state "Authenticity (auth_status)" as auth {
        [*] --> pending_auth: Job added to DB
        pending_auth --> processing_auth: verify_node picks it up
        processing_auth --> completed_auth: Check done
        processing_auth --> failed_auth: Error
    }

    note right of eval: Resets on profile change
    note right of auth: Never resets (job-specific)
```

Key insight: **scoring is candidate-specific** (resets when profile changes) but **authenticity is job-specific** (runs once, never resets).

---

## How the Profile Drives Everything

The `UserProfile` model generates three outputs that control the entire pipeline:

```mermaid
graph LR
    Profile["UserProfile"]

    Profile -->|to_search_queries| Queries["Search Queries<br/>e.g. 'mechanical engineering intern india'"]
    Profile -->|to_filter_config| FilterCfg["Filter Config<br/>wanted_stack + wanted_locations<br/>+ exclude_patterns"]
    Profile -->|to_candidate_profile| PromptText["LLM Prompt Text<br/>'Candidate: fresher in Mechanical<br/>engineering, skills: CAD, SolidWorks...'"]

    Queries --> IngestNode["ingest_node<br/>(what to search for)"]
    FilterCfg --> FilterNode["filter_node<br/>(what to keep/reject)"]
    PromptText --> ScoreNode["score_node<br/>(how to evaluate matches)"]
```

When you save a profile, the API resets `eval_status` to `'pending'` for all jobs — so the next pipeline run re-scores everything against your updated profile.

---

## Database Schema

```mermaid
erDiagram
    jobs {
        int id PK
        text company
        text title
        text url
        text source
        text location
        text description
        text seniority
        text posted_at
        int score "0-100 match score"
        text score_reason
        int authenticity_score "0-100"
        text red_flags "pipe-separated"
        int notified "0 or 1"
        int passed_filter "0 or 1"
        text eval_status "pending|processing|completed|failed"
        text auth_status "pending|processing|completed|failed"
        text created_at
    }

    profiles {
        int id PK "always 1"
        text data "JSON blob of UserProfile"
    }

    jobs ||--o{ profiles : "scored against"
```

Deduplication key: `UNIQUE(company, title, url)` — same job from two sources is treated as one.

---

## Filtering Logic Explained

The filter has four layers, applied in order:

```mermaid
flowchart TD
    Job["Incoming Job"] --> TitleCheck{"Title contains<br/>Senior/Lead/Manager/Principal<br/>Staff/Director/VP/Architect?"}
    TitleCheck -->|Yes| EntryOverride{"But also contains<br/>Intern/Junior/Fresher<br/>Graduate/Trainee?"}
    EntryOverride -->|No| Reject["REJECTED"]
    EntryOverride -->|Yes| ExpCheck
    TitleCheck -->|No| ExpCheck

    ExpCheck{"Description mentions<br/>3+ years experience?"}
    ExpCheck -->|Yes| Reject
    ExpCheck -->|No| ScamCheck

    ScamCheck{"Contains 'paid training'<br/>'registration fee'<br/>'security deposit'?"}
    ScamCheck -->|Yes| Reject
    ScamCheck -->|No| PositiveCheck

    PositiveCheck{"Has entry-level keyword<br/>OR discipline/skill keyword?"}
    PositiveCheck -->|No| Reject
    PositiveCheck -->|Yes| LocationCheck

    LocationCheck{"Location matches<br/>profile preferences?"}
    LocationCheck -->|No| Reject
    LocationCheck -->|Yes| Accept["ACCEPTED<br/>passed_filter = 1"]
```

The filter runs on **ALL stored jobs** each pipeline run — not just new ones. This means changing your profile retroactively re-filters everything.

---

## LLM Integration

```mermaid
sequenceDiagram
    participant Node as Pipeline Node
    participant LLM as llm.py
    participant LC as LangChain
    participant Groq as Groq API

    Note over Node: Scoring a job
    Node->>LLM: complete_structured(prompt, ScoreResult)
    LLM->>LC: llm.with_structured_output(ScoreResult)
    LC->>Groq: Chat completion with JSON schema
    Groq-->>LC: {"score": 82, "reason": "Good match..."}
    LC-->>LLM: ScoreResult(score=82, reason="Good match...")
    LLM-->>Node: Validated Pydantic model

    Note over Node: If Groq fails, swap provider:
    Note over Groq: .env: LLM_PROVIDER=openai
    Note over Groq: .env: LLM_PROVIDER=anthropic
```

The LLM is used in three places:
1. **Scoring** (`scorer.py`) — "How well does this job match the candidate?" → `ScoreResult`
2. **Authenticity** (`authenticity.py`) — "Is this job posting legitimate?" → `AuthenticityResult`
3. **Resume parsing** (`profile.py`) — "Extract skills/roles/discipline from this resume" → `ResumeProfile`

All three use `complete_structured()` which returns a validated Pydantic model — no manual JSON parsing.

---

## Frontend ↔ Backend Communication

```mermaid
sequenceDiagram
    participant Browser
    participant Next as Next.js (:3000)
    participant FastAPI as FastAPI (:8000)
    participant DB as SQLite

    Note over Browser: User opens dashboard
    Browser->>Next: GET /
    Next->>FastAPI: GET /api/jobs?sort_by=score
    FastAPI->>DB: SELECT * FROM jobs WHERE passed_filter=1
    DB-->>FastAPI: Job rows
    FastAPI-->>Next: {jobs: [...], total: N}
    Next-->>Browser: Rendered job cards

    Note over Browser: User clicks "Run Pipeline"
    Browser->>Next: POST /api/run
    Next->>FastAPI: POST /api/run
    FastAPI->>FastAPI: Start pipeline in background thread
    FastAPI-->>Next: {ok: true}

    loop Every 2 seconds
        Browser->>Next: GET /api/run/status
        Next->>FastAPI: GET /api/run/status
        FastAPI-->>Next: {running: true, logs: [...]}
        Next-->>Browser: Update log panel
    end
```

The Next.js dev server proxies `/api/*` to FastAPI via `next.config.js` rewrites — the browser never talks to port 8000 directly.

---

## Project Directory Map

```
/workshop
├── src/jobagent/
│   ├── config.py           ← START HERE: env vars, API URLs, constants
│   ├── models.py           ← Job dataclass + Pydantic LLM output schemas
│   ├── store.py            ← SQLite: add, dedup, query, status tracking
│   ├── profile.py          ← UserProfile + 14 discipline keyword sets
│   ├── llm.py              ← LangChain wrapper (Groq/OpenAI/Anthropic)
│   ├── filters.py          ← Senior title exclusion + keyword filters
│   ├── scorer.py           ← LLM job scoring (0-100)
│   ├── authenticity.py     ← Rule-based + LLM scam detection
│   ├── notify.py           ← Telegram message sender
│   ├── agent.py            ← LangGraph StateGraph (the pipeline)
│   ├── api.py              ← FastAPI REST endpoints
│   ├── run.py              ← CLI entry point
│   └── sources/            ← 9 job scrapers (see table above)
│
├── frontend/src/
│   ├── app/page.tsx        ← Dashboard: stats + job cards + filters
│   ├── app/profile/page.tsx ← Profile form: skills, roles, resume upload
│   ├── app/settings/page.tsx ← Pipeline trigger + live logs
│   ├── components/         ← Sidebar, TagInput
│   └── lib/api.ts          ← TypeScript API client
│
├── tests/                  ← 94 tests, all mocked
├── samples/                ← Fake JSON/EML for testing
├── .env.example            ← Template for credentials
├── pyproject.toml          ← Python project config
└── frontend/package.json   ← Node.js project config
```

---

## How to Run

**Terminal 1 — Backend:**
```bash
uv run uvicorn jobagent.api:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd frontend && npm run dev
```

Open http://localhost:3000

**Tests (no API keys needed):**
```bash
uv run python -m pytest tests/ -v
```

---

## Key Design Decisions

| Decision | Why |
|----------|-----|
| **SQLite, not Postgres** | Single-user tool, zero setup, file-based DB |
| **LangGraph StateGraph** | Each pipeline step is a testable node; graph is extensible |
| **Pydantic structured output** | LLM returns validated models, never raw JSON strings |
| **Two status tracks** | Scoring is candidate-dependent (resets), authenticity is job-dependent (doesn't) |
| **Filter re-runs on all jobs** | Profile changes retroactively affect previously stored jobs |
| **Discipline keywords** | Each engineering field has its own term list for filtering |
| **9 sources, 1 pattern** | Every source has `fetch()`, `parse_response()`, `ingest()` |
| **Thread lock on pipeline** | Prevents concurrent pipeline runs from the API |
| **Next.js proxy** | Frontend talks to `/api/*` — Next.js rewrites to FastAPI |

---

## Version History

| Version | Commit | What changed |
|---------|--------|-------------|
| v1 | `ddf61ab` | Sample data, custom LLM, linear pipeline |
| v2 | `95bb77e` | Live scrapers, LangChain/LangGraph, central config |
| v3 | `5c640b7` | FastAPI + Next.js frontend, dynamic profiles |
| v3.1 | `9d8b13f` | Seniority exclusion filter, passed_filter column |
| v4 | `8247490` | eval/auth status, pipeline lock, 14 engineering disciplines |
