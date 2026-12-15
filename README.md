# Job Agent

An AI-powered job hunting agent that finds **internship and fresher software roles**, scores them against your profile, checks company authenticity, and notifies you via Telegram.

Built with **LangChain**, **LangGraph**, **Groq** (Llama 3.3 70B), **FastAPI**, and **Next.js**.

## How It Works

```
Ingest (9 sources) → Dedupe (SQLite) → Filter (seniority + profile) → Score (LLM) → Verify Authenticity → Notify (Telegram)
```

The pipeline is orchestrated as a **LangGraph StateGraph** — each step is a graph node. It's idempotent: re-runs skip already-seen jobs and already-notified ones. Only intern/fresher/entry-level roles pass the filter — senior, lead, manager, and other experienced titles are blocked.

## Features

- **Profile-driven filtering** — set your skills, roles, locations, and experience level from the UI; the pipeline adapts dynamically
- **Resume upload** — upload a PDF resume and the LLM auto-extracts your skills/roles/experience
- **9 job sources** — RemoteOK, Remotive, Arbeitnow, The Muse, JSearch (LinkedIn/Indeed), Greenhouse, Lever, Ashby, Gmail alerts
- **LLM scoring** — each job scored 0-100 against your profile using structured output
- **Authenticity checking** — rule-based + LLM detection of scams, fees, fake listings
- **Telegram notifications** — high-scoring jobs sent to your phone
- **Web dashboard** — browse, filter, and sort all discovered jobs

## Job Sources

| Source | Type | Auth Required |
|--------|------|---------------|
| [RemoteOK](https://remoteok.com) | Public JSON API | None |
| [Remotive](https://remotive.com) | Public JSON API | None |
| [Arbeitnow](https://www.arbeitnow.com) | Public JSON API | None |
| [The Muse](https://www.themuse.com) | Public JSON API | None |
| [JSearch](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) | RapidAPI (LinkedIn/Indeed/Glassdoor aggregator) | RapidAPI key |
| [Greenhouse](https://www.greenhouse.io) | Per-company public board API | None |
| [Lever](https://www.lever.co) | Per-company public board API | None |
| [Ashby](https://www.ashbyhq.com) | Per-company public board API | None |
| Gmail Alerts | Local `.eml` file parsing | None |

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip
- Node.js 18+ and npm (for frontend)

### Setup

```bash
# Clone the repo
git clone <your-repo-url>
cd jobagent

# Install backend
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"

# Install frontend
cd frontend
npm install
cd ..

# Configure credentials
cp .env.example .env
# Edit .env with your real API keys (see Configuration below)
```

### Run

You need two terminals:

**Terminal 1 — Backend (FastAPI):**
```bash
uv run uvicorn jobagent.api:app --reload --port 8000
```

**Terminal 2 — Frontend (Next.js):**
```bash
cd frontend
npm run dev
```

Then open **http://localhost:3000** in your browser.

The frontend proxies `/api/*` requests to the FastAPI backend at `:8000`.

**CLI-only (no frontend):**
```bash
python -m jobagent.run
```

### Run Tests

```bash
python -m pytest tests/ -v
```

All 84 tests run with mocked APIs — no real network calls or API keys needed.

## Frontend Pages

### Dashboard (`/`)
- Stats bar: total jobs, new today, avg score, flagged
- Job card grid with match score, authenticity score, source badge, red flags
- Filter by source, sort by score/date/authenticity, min score slider
- Pagination

### Profile (`/profile`)
- Skills tag input (type and press Enter)
- Preferred roles (Backend, Frontend, Full Stack, Data Science, DevOps, ML/AI, Mobile, QA)
- Experience level (Fresher, 0-1 years, 1-2 years)
- Location preferences
- Exclude keywords (pre-filled with "paid training", "registration fee", "security deposit")
- Resume PDF upload — LLM extracts profile details automatically

### Settings (`/settings`)
- Run Pipeline button with live log output
- Pipeline status indicator and last run timestamp
- Configuration display: LLM provider, model, min score, Telegram status

## Configuration

All settings live in `.env`. Copy `.env.example` to get started:

```bash
# LLM Provider (groq | openai | anthropic)
LLM_PROVIDER=groq
LLM_API_KEY=your-groq-api-key-here        # Get free at https://console.groq.com
LLM_MODEL=llama-3.3-70b-versatile
LLM_TEMPERATURE=0.3

# Telegram Bot
TELEGRAM_BOT_TOKEN=your-telegram-bot-token  # Create via @BotFather on Telegram
TELEGRAM_CHAT_ID=your-telegram-chat-id      # Get via @userinfobot

# JSearch / RapidAPI (optional — for LinkedIn/Indeed/Glassdoor)
JSEARCH_API_KEY=your-rapidapi-key-here      # Free tier: 500 req/month

# Pipeline
MIN_SCORE=50                                # Only notify jobs scoring >= this
```

### Switching LLM Providers

Change `LLM_PROVIDER` and `LLM_MODEL` in `.env`:

| Provider | LLM_PROVIDER | LLM_MODEL | Get API Key |
|----------|-------------|-----------|-------------|
| Groq | `groq` | `llama-3.3-70b-versatile` | [console.groq.com](https://console.groq.com) |
| OpenAI | `openai` | `gpt-4o-mini` | [platform.openai.com](https://platform.openai.com) |
| Anthropic | `anthropic` | `claude-sonnet-4-20250514` | [console.anthropic.com](https://console.anthropic.com) |

For OpenAI or Anthropic, install the extra LangChain package:
```bash
uv pip install langchain-openai    # for OpenAI
uv pip install langchain-anthropic  # for Anthropic
```

## Project Structure

```
src/jobagent/
├── config.py           # Central config — API URLs, LLM settings, constants
├── models.py           # Job dataclass + Pydantic models for LLM output
├── store.py            # SQLite storage with passed_filter tracking
├── filters.py          # Seniority exclusion + keyword/location filters
├── llm.py              # LangChain LLM wrapper (Groq/OpenAI/Anthropic)
├── scorer.py           # LLM-based job scoring (0-100) with structured output
├── authenticity.py     # Rule-based + LLM red flag detection
├── notify.py           # Telegram message sender
├── profile.py          # User profile model, store, resume parsing
├── api.py              # FastAPI REST API for frontend
├── agent.py            # LangGraph StateGraph pipeline orchestration
├── run.py              # Entry point — builds and invokes the agent
└── sources/
    ├── remoteok.py     # RemoteOK public API
    ├── remotive.py     # Remotive public API
    ├── arbeitnow.py    # Arbeitnow public API
    ├── themuse.py      # The Muse public API
    ├── jsearch.py      # JSearch/RapidAPI (LinkedIn, Indeed, Glassdoor)
    ├── greenhouse.py   # Greenhouse per-company board API
    ├── lever.py        # Lever per-company board API
    ├── ashby.py        # Ashby per-company board API
    └── gmail_alerts.py # Local .eml file parser

frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx          # Root layout with sidebar
│   │   ├── page.tsx            # Dashboard — job cards, stats, filters
│   │   ├── profile/page.tsx    # Profile setup form + resume upload
│   │   └── settings/page.tsx   # Pipeline trigger + logs + config
│   ├── components/
│   │   ├── sidebar.tsx         # Navigation sidebar
│   │   └── tag-input.tsx       # Reusable tag input component
│   └── lib/
│       └── api.ts              # TypeScript API client
├── next.config.js              # API proxy to FastAPI backend
├── tailwind.config.ts          # Tailwind CSS config
└── package.json

tests/                  # 84 tests, all mocked — no network calls
samples/                # Sample data for each source
```

## Pipeline Details

### Filtering

Jobs are strictly filtered for intern/fresher/entry-level roles:
- **Title exclusion** — Senior, Lead, Manager, Principal, Staff, Director, Architect, VP are blocked
- **Entry-level keywords** — intern, fresher, junior, entry level, graduate, trainee, apprentice
- **Experience exclusion** — jobs requiring 3+ years are dropped
- **Scam exclusion** — paid training, registration fees, security deposits
- **Profile-driven** — your skills, locations, and exclude keywords from the profile page

The filter re-evaluates ALL stored jobs each pipeline run, so profile changes apply retroactively.

### Scoring

The LLM scores each job 0-100 based on your profile. It returns structured JSON via LangChain's `.with_structured_output()`:
```json
{"score": 82, "reason": "Strong match — Node.js/MongoDB intern role in Bangalore"}
```

### Authenticity Checking

Two-layer check:
1. **Rule-based** — catches registration fees, WhatsApp-only contact, free-mail domains (gmail/yahoo for HR contact), guaranteed placement scams
2. **LLM-based** — deeper analysis of the posting for scam patterns

Red flags reduce the authenticity score by 15 points each.

### Notifications

Jobs scoring above `MIN_SCORE` (default 50) get sent to Telegram with:
- Job title and company
- Location
- Match score and reason
- Authenticity score
- Red flags (if any)
- Apply link

## Tech Stack

- **Python 3.11+** — core language
- **LangChain + LangGraph** — LLM orchestration and pipeline graph
- **Groq** (default) — fast, free-tier LLM inference
- **FastAPI** — REST API backend
- **SQLite** — local job storage and deduplication
- **Pydantic** — structured LLM output validation and profile model
- **Next.js 14** — React frontend with App Router
- **TailwindCSS** — UI styling
- **Requests** — HTTP client for job APIs
- **pytest** — testing framework (84 tests)

## License

MIT
