from dataclasses import dataclass, field
from datetime import UTC, datetime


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
