import re

from jobagent.llm import complete_structured
from jobagent.models import AuthenticityResult, Job

FREE_MAIL_DOMAINS = [
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
    "protonmail.com", "aol.com", "yandex.com",
]

RULE_RED_FLAGS = {
    r"registration\s*fee": "Charges registration fee",
    r"security\s*deposit": "Asks for security deposit",
    r"whatsapp\s*only": "WhatsApp-only contact",
    r"send\s*(money|payment|fee)": "Asks for payment",
    r"guaranteed\s*(placement|job)": "Guarantees placement",
    r"work\s*from\s*home.*\$?\d+.*per\s*(day|hour)": "Unrealistic pay claims",
}

AUTH_PROMPT = """Assess this job posting's authenticity.

Job:
- Title: {title}
- Company: {company}
- URL: {url}
- Description: {description}

Check for: fake companies, scam patterns, unrealistic promises, fees, missing company info.
High score = likely legitimate. Empty red_flags if none found."""


def check_authenticity(job: Job) -> tuple[int, list[str]]:
    red_flags = _rule_based_flags(job)

    prompt = AUTH_PROMPT.format(
        title=job.title,
        company=job.company,
        url=job.url,
        description=job.description[:500],
    )
    try:
        result = complete_structured(prompt, AuthenticityResult)
        llm_score = result.authenticity_score
        llm_flags = result.red_flags
        red_flags.extend(f for f in llm_flags if f not in red_flags)
    except Exception:
        llm_score = 50

    penalty = len(red_flags) * 15
    final_score = max(0, llm_score - penalty)
    return final_score, red_flags


def _rule_based_flags(job: Job) -> list[str]:
    flags = []
    text = f"{job.title} {job.description}".lower()

    for pattern, flag in RULE_RED_FLAGS.items():
        if re.search(pattern, text):
            flags.append(flag)

    if _has_free_mail_contact(job.description):
        flags.append("Uses free-mail domain for contact")

    return flags


def _has_free_mail_contact(text: str) -> bool:
    emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    return any(
        any(email.lower().endswith(f"@{domain}") for domain in FREE_MAIL_DOMAINS)
        for email in emails
    )
