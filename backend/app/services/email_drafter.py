"""
Generate personalized cold email drafts using GPT-4o.
Two modes:
  (a) Job-linked: resume + job description + HR contact → targeted email
  (b) Direct: resume + HR contact + company → open-application email
"""
from typing import Optional
from openai import AsyncOpenAI
from app.core.config import get_settings

settings = get_settings()

JOB_LINKED_SYSTEM = """You are an expert at writing concise, personalized cold emails for job seekers.
Write professional but human-sounding emails. Keep them under 200 words.
Output ONLY the email — start with Subject: on the first line, then a blank line, then the body.
Do not add any explanation or commentary."""

JOB_LINKED_PROMPT = """Write a cold email from a job seeker to an HR contact about a specific role.

Candidate:
- Name context: (the sender, they will add their name)
- Most recent title: {most_recent_title}
- Seniority: {seniority_level}
- Key skills: {skills}
- Years of experience: {years_experience}
- Summary: {summary}

HR Contact:
- Name: {contact_name}
- Title: {contact_title}
- Company: {company_name}

Job:
- Title: {job_title}
- Description excerpt: {job_description_excerpt}

Write a cold email expressing interest in the {job_title} role at {company_name}.
Reference 2-3 specific relevant skills.
Keep it under 200 words. Start with "Subject:" on line 1."""

DIRECT_SYSTEM = """You are an expert at writing open-application cold emails for job seekers.
Write professional but warm emails that express genuine interest in working at the company.
Keep them under 180 words. Output ONLY the email starting with Subject: on line 1."""

DIRECT_PROMPT = """Write an open-application cold email from a job seeker to an HR contact.

Candidate:
- Most recent title: {most_recent_title}
- Seniority: {seniority_level}
- Key skills: {skills}
- Target roles: {target_titles}
- Summary: {summary}

HR Contact:
- Name: {contact_name}
- Title: {contact_title}
- Company: {company_name}

Write a cold email expressing general interest in opportunities at {company_name}.
Keep it under 180 words. Start with "Subject:" on line 1."""


def _parse_subject_body(raw: str) -> tuple[str, str]:
    """
    Split GPT output into (subject, body).
    Expects "Subject: ..." on the first line.
    """
    lines = raw.strip().splitlines()
    subject = ""
    body_lines = []
    found_subject = False

    for line in lines:
        if not found_subject and line.lower().startswith("subject:"):
            subject = line.split(":", 1)[1].strip()
            found_subject = True
        elif found_subject:
            body_lines.append(line)

    body = "\n".join(body_lines).strip()
    if not subject:
        subject = "Exploring opportunities"
    if not body:
        body = raw.strip()

    return subject, body


async def draft_email(
    profile: dict,
    contact_name: str,
    contact_title: str,
    company_name: str,
    job_title: Optional[str] = None,
    job_description: Optional[str] = None,
) -> tuple[str, str]:
    """
    Generate a cold email draft.
    Returns (subject, body).
    Raises RuntimeError on API failure.
    """
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    skills_str = ", ".join(profile.get("skills", [])[:15])
    target_titles_str = ", ".join(profile.get("target_titles", []))

    if job_title and job_description:
        # Mode A: job-linked
        prompt = JOB_LINKED_PROMPT.format(
            most_recent_title=profile.get("most_recent_title", ""),
            seniority_level=profile.get("seniority_level", "Mid"),
            skills=skills_str,
            years_experience=profile.get("years_experience", 0),
            summary=profile.get("summary", ""),
            contact_name=contact_name,
            contact_title=contact_title,
            company_name=company_name,
            job_title=job_title,
            job_description_excerpt=(job_description or "")[:800],
        )
        system = JOB_LINKED_SYSTEM
    else:
        # Mode B: direct / open application
        prompt = DIRECT_PROMPT.format(
            most_recent_title=profile.get("most_recent_title", ""),
            seniority_level=profile.get("seniority_level", "Mid"),
            skills=skills_str,
            target_titles=target_titles_str,
            summary=profile.get("summary", ""),
            contact_name=contact_name,
            contact_title=contact_title,
            company_name=company_name,
        )
        system = DIRECT_SYSTEM

    response = await client.chat.completions.create(
        model=settings.openai_model_draft,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=400,
    )

    raw = response.choices[0].message.content or ""
    return _parse_subject_body(raw)
