import json

from jobagent.llm import complete
from jobagent.models import Job

PROFILE = (
    "Candidate profile: fresher/intern looking for backend or full-stack roles. "
    "Stack: Node.js, Express, MongoDB, React, AI/ML integrations. "
    "Location: India or remote. Exclude: 3+ years experience, paid training, registration fees."
)

SCORE_PROMPT = """Rate how well this job matches the candidate profile. Return JSON only.

{profile}

Job:
- Title: {title}
- Company: {company}
- Location: {location}
- Description: {description}

Return exactly: {{"score": <0-100>, "reason": "<one-line reason>"}}"""


def score_job(job: Job) -> tuple[int, str]:
    prompt = SCORE_PROMPT.format(
        profile=PROFILE,
        title=job.title,
        company=job.company,
        location=job.location,
        description=job.description[:500],
    )
    raw = complete(prompt)
    try:
        data = json.loads(raw)
        score = max(0, min(100, int(data["score"])))
        reason = str(data.get("reason", ""))
        return score, reason
    except (json.JSONDecodeError, KeyError, ValueError):
        return 0, f"LLM parse error: {raw[:100]}"
