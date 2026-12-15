# Job Agent (Version 1)

Goal: find internship/fresher software jobs, score them, check company
authenticity, and notify via Telegram.

## Hard rules
- NO real personal data in this environment: no real resume, name, email,
  phone, Gmail credentials, or Telegram token. Use fake/placeholder data.
- All secrets come from `.env` (gitignored). Keep `.env.example` updated.
- Do not copy or reuse files from /workshop (AWS-provided material).
- Commit after every working module. Push if the remote works.

## Stack
Python 3.11+, uv, SQLite, pytest, requests. Keep dependencies minimal.

## Structure
src/jobagent/
  sources/    # gmail_alerts.py (parses local .eml files), greenhouse.py,
              # lever.py, ashby.py (read saved sample JSON in tests)
  models.py   # Job dataclass
  store.py    # SQLite, dedupe by (company, title, url)
  filters.py  # hard keyword/location/seniority filters
  scorer.py   # score 0-100 + one-line reason
  llm.py      # ONE function `complete(prompt)`; provider swappable
  authenticity.py  # score + red flags (fees, WhatsApp-only, free-mail contact)
  notify.py   # Telegram sender, token from env
  run.py      # pipeline: ingest -> dedupe -> filter -> score -> verify -> notify
tests/, samples/ (fake .eml and JSON)

## Conventions
- One module at a time, each with a pytest test using sample data.
- No network calls in tests. Mock them.
- Pipeline must be safe to re-run (idempotent, no duplicate notifications).

## Profile (fake, for dev)
Roles: backend/full-stack intern, fresher. Stack: Node, Express, MongoDB,
React, AI/ML integrations. Location: India or remote. Exclude: 3+ years
experience, paid training, registration fees.