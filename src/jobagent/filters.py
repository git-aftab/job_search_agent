from __future__ import annotations

import re
from typing import TYPE_CHECKING

from jobagent.models import Job

if TYPE_CHECKING:
    from jobagent.profile import UserProfile

WANTED_KEYWORDS = [
    "intern", "fresher", "junior", "entry level", "entry-level",
    "0-1 year", "0-1 years", "graduate", "trainee",
]

WANTED_STACK = [
    "node", "express", "mongodb", "react", "javascript", "typescript",
    "python", "django", "flask", "machine learning",
    "full stack", "full-stack", "backend", "back-end", "front-end", "frontend",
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


def passes_filter(job: Job) -> bool:
    text = f"{job.title} {job.description} {job.seniority}".lower()
    location = job.location.lower()

    for pattern in EXCLUDE_PATTERNS:
        if re.search(pattern, text):
            return False

    has_keyword = any(kw in text for kw in WANTED_KEYWORDS)
    has_stack = any(kw in text for kw in WANTED_STACK) or any(re.search(p, text) for p in WANTED_STACK_REGEX)
    has_location = any(loc in location for loc in WANTED_LOCATIONS) or location == ""

    return (has_keyword or has_stack) and has_location


def filter_jobs(jobs: list[Job]) -> list[Job]:
    return [j for j in jobs if passes_filter(j)]


def passes_filter_with_profile(job: Job, profile: UserProfile) -> bool:
    config = profile.to_filter_config()
    text = f"{job.title} {job.description} {job.seniority}".lower()
    location = job.location.lower()

    for pattern in config["exclude_patterns"]:
        if re.search(pattern, text):
            return False

    has_keyword = any(kw in text for kw in WANTED_KEYWORDS)
    has_stack = any(kw in text for kw in config["wanted_stack"]) if config["wanted_stack"] else any(kw in text for kw in WANTED_STACK)
    has_location = any(loc in location for loc in config["wanted_locations"]) if config["wanted_locations"] else (location == "" or True)

    return (has_keyword or has_stack) and has_location


def filter_jobs_with_profile(jobs: list[Job], profile: UserProfile) -> list[Job]:
    return [j for j in jobs if passes_filter_with_profile(j, profile)]
