from __future__ import annotations

import re
from typing import TYPE_CHECKING

from jobagent.models import Job

if TYPE_CHECKING:
    from jobagent.profile import UserProfile

ENTRY_LEVEL_KEYWORDS = [
    "intern", "fresher", "junior", "entry level", "entry-level",
    "0-1 year", "0-1 years", "graduate", "trainee", "apprentice",
    "new grad", "new graduate", "campus", "co-op", "coop",
]

EXCLUDE_TITLE_PATTERNS = [
    r"\bsenior\b", r"\bsr\.?\b", r"\blead\b", r"\bprincipal\b",
    r"\bstaff\b", r"\bmanager\b", r"\bdirector\b", r"\bhead\b",
    r"\bvp\b", r"\barchitect\b", r"\bexecutive\b", r"\bchief\b",
    r"\b(?:ii|iii|iv)\b", r"\blevel\s*[3-9]\b",
]

WANTED_STACK = [
    "node", "express", "mongodb", "react", "javascript", "typescript",
    "python", "django", "flask", "machine learning",
    "full stack", "full-stack", "backend", "back-end", "front-end", "frontend",
    "software engineer", "software developer", "sde", "web developer",
]

WANTED_STACK_REGEX = [
    r"\bai\b", r"\bml\b",
]

WANTED_LOCATIONS = [
    "india", "remote", "bangalore", "bengaluru", "mumbai", "delhi",
    "hyderabad", "pune", "chennai", "kolkata", "noida", "gurgaon", "gurugram",
]

EXCLUDE_PATTERNS = [
    r"\b3\+?\s*years", r"\b4\+?\s*years", r"\b5\+?\s*years",
    r"\b6\+?\s*years", r"\b7\+?\s*years", r"\b8\+?\s*years",
    r"\b10\+?\s*years",
    r"paid training", r"registration fee", r"security deposit",
]


def _is_senior_title(title: str) -> bool:
    lower = title.lower()
    if any(kw in lower for kw in ENTRY_LEVEL_KEYWORDS):
        return False
    return any(re.search(p, lower) for p in EXCLUDE_TITLE_PATTERNS)


def passes_filter(job: Job) -> bool:
    title = job.title.lower()
    text = f"{title} {job.description} {job.seniority}".lower()
    location = job.location.lower()

    if _is_senior_title(job.title):
        return False

    for pattern in EXCLUDE_PATTERNS:
        if re.search(pattern, text):
            return False

    has_entry_keyword = any(kw in text for kw in ENTRY_LEVEL_KEYWORDS)
    has_stack = any(kw in text for kw in WANTED_STACK) or any(re.search(p, text) for p in WANTED_STACK_REGEX)
    has_location = any(loc in location for loc in WANTED_LOCATIONS) or location == ""

    return (has_entry_keyword or has_stack) and has_location


def filter_jobs(jobs: list[Job]) -> list[Job]:
    return [j for j in jobs if passes_filter(j)]


def passes_filter_with_profile(job: Job, profile: UserProfile) -> bool:
    config = profile.to_filter_config()
    text = f"{job.title} {job.description} {job.seniority}".lower()
    location = job.location.lower()

    if _is_senior_title(job.title):
        return False

    for pattern in config["exclude_patterns"]:
        if re.search(pattern, text):
            return False

    has_entry_keyword = any(kw in text for kw in ENTRY_LEVEL_KEYWORDS)
    has_stack = any(kw in text for kw in config["wanted_stack"]) if config["wanted_stack"] else any(kw in text for kw in WANTED_STACK)
    has_location = any(loc in location for loc in config["wanted_locations"]) if config["wanted_locations"] else (location == "" or True)

    return (has_entry_keyword or has_stack) and has_location


def filter_jobs_with_profile(jobs: list[Job], profile: UserProfile) -> list[Job]:
    return [j for j in jobs if passes_filter_with_profile(j, profile)]
