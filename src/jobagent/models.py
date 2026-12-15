from dataclasses import dataclass, field
from datetime import UTC, datetime

from pydantic import BaseModel, Field


@dataclass
class Job:
    company: str
    title: str
    url: str
    source: str
    location: str = ""
    description: str = ""
    seniority: str = ""
    posted_at: str = ""
    score: int = 0
    score_reason: str = ""
    authenticity_score: int = 0
    red_flags: list[str] = field(default_factory=list)
    notified: bool = False
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


class ScoreResult(BaseModel):
    """LLM structured output for job scoring."""
    score: int = Field(ge=0, le=100, description="How well the job matches the candidate profile (0-100)")
    reason: str = Field(description="One-line explanation of the score")


class AuthenticityResult(BaseModel):
    """LLM structured output for authenticity checking."""
    authenticity_score: int = Field(ge=0, le=100, description="How likely the job posting is legitimate (0-100)")
    red_flags: list[str] = Field(default_factory=list, description="List of red flags found, empty if none")
