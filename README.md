# Job Agent

An AI-powered job hunting agent that finds internship and fresher software roles, scores them against your profile, checks company authenticity, and notifies you via Telegram.

Built with **LangChain**, **LangGraph**, and **Groq** (Llama 3.3 70B).

## How It Works

```
Ingest (9 sources) → Dedupe (SQLite) → Filter → Score (LLM) → Verify Authenticity → Notify (Telegram)
```

The pipeline is orchestrated as a **LangGraph StateGraph** — each step is a graph node. It's idempotent: re-runs skip already-seen jobs and already-notified ones.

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

### Setup

```bash
# Clone the repo
git clone <your-repo-url>
cd jobagent

# Create virtual environment and install
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"

# Configure credentials
cp .env.example .env
# Edit .env with your real API keys (see Configuration below)
```

### Run

```bash
# Run the full pipeline
python -m jobagent.run
```

### Run Tests

```bash
python -m pytest tests/ -v
```

All 64 tests run with mocked APIs — no real network calls or API keys needed.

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

### Customizing Job Sources

Edit `src/jobagent/config.py` to change:

- **`SEARCH_QUERIES`** — what to search for across sources
- **`GREENHOUSE_COMPANIES`**, **`LEVER_COMPANIES`**, **`ASHBY_COMPANIES`** — which company boards to scrape
- **`CANDIDATE_PROFILE`** — the profile used for LLM scoring

## Project Structure

```
src/jobagent/
├── config.py           # Central config — API URLs, LLM settings, constants
├── models.py           # Job dataclass + Pydantic models for LLM output
├── store.py            # SQLite storage, deduplicates by (company, title, url)
├── filters.py          # Keyword/location/seniority hard filters
├── llm.py              # LangChain LLM wrapper (Groq/OpenAI/Anthropic)
├── scorer.py           # LLM-based job scoring (0-100) with structured output
├── authenticity.py     # Rule-based + LLM red flag detection
├── notify.py           # Telegram message sender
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

tests/                  # 64 tests, all mocked — no network calls
samples/                # Fake sample data for each source
```

## Pipeline Details

### Scoring

The LLM scores each job 0–100 based on the candidate profile. It returns structured JSON via LangChain's `.with_structured_output()`:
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
- **SQLite** — local job storage and deduplication
- **Pydantic** — structured LLM output validation
- **Requests** — HTTP client for job APIs
- **pytest** — testing framework

## License

MIT
