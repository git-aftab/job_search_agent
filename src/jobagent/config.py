import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- LLM ---
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")
LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
LLM_MODEL: str = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))

# --- Telegram ---
TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_API_URL: str = "https://api.telegram.org/bot{token}/sendMessage"

# --- Job Source APIs ---
REMOTEOK_API: str = "https://remoteok.com/api"
REMOTIVE_API: str = "https://remotive.com/api/remote-jobs"
ARBEITNOW_API: str = "https://www.arbeitnow.com/api/job-board-api"
THEMUSE_API: str = "https://www.themuse.com/api/public/jobs"
JSEARCH_API: str = "https://jsearch.p.rapidapi.com/search"
JSEARCH_API_KEY: str = os.getenv("JSEARCH_API_KEY", "")
JSEARCH_API_HOST: str = "jsearch.p.rapidapi.com"

# --- Per-company board APIs ---
GREENHOUSE_API: str = "https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
LEVER_API: str = "https://api.lever.co/v0/postings/{company}"
ASHBY_API: str = "https://api.ashbyhq.com/posting-api/job-board/{company}"

GREENHOUSE_COMPANIES: list[str] = ["figma", "airtable", "notion", "stripe"]
LEVER_COMPANIES: list[str] = ["netflix", "twitch"]
ASHBY_COMPANIES: list[str] = ["cloudflare"]

# --- Pipeline ---
MIN_SCORE: int = int(os.getenv("MIN_SCORE", "50"))
SEARCH_QUERIES: list[str] = [
    "backend intern india",
    "fullstack fresher remote",
    "software engineer intern india",
    "junior developer react node",
    "entry level backend developer",
]

# --- Candidate Profile ---
CANDIDATE_PROFILE: str = (
    "Candidate profile: fresher/intern looking for backend or full-stack roles. "
    "Stack: Node.js, Express, MongoDB, React, AI/ML integrations. "
    "Location: India or remote. Exclude: 3+ years experience, paid training, registration fees."
)

# --- Paths ---
PROJECT_ROOT: Path = Path(__file__).parent.parent.parent
SAMPLES_DIR: Path = PROJECT_ROOT / "samples"
DEFAULT_DB: Path = PROJECT_ROOT / "jobagent.db"
