from jobagent.config import CANDIDATE_PROFILE
from jobagent.llm import complete_structured
from jobagent.models import Job, ScoreResult

SCORE_PROMPT = """Rate how well this job matches the candidate profile.

{profile}

Job:
- Title: {title}
- Company: {company}
- Location: {location}
- Description: {description}

Consider: discipline relevance, skill overlap, seniority match, and location fit.
Score 0-100 and give a one-line reason."""


def score_job(job: Job, profile_text: str | None = None) -> tuple[int, str]:
    prompt = SCORE_PROMPT.format(
        profile=profile_text or CANDIDATE_PROFILE,
        title=job.title,
        company=job.company,
        location=job.location,
        description=job.description[:500],
    )
    try:
        result = complete_structured(prompt, ScoreResult)
        return result.score, result.reason
    except Exception as e:
        return 0, f"Scoring error: {e}"
