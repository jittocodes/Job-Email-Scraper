"""
Score job listings against a resume profile using GPT-4o-mini.
All jobs are scored concurrently for speed.
"""
import asyncio
import json
from openai import AsyncOpenAI
from app.core.config import get_settings

settings = get_settings()

SCORE_SYSTEM = (
    "You are a job-fit analyst. Given a candidate profile and a job description, "
    "output ONLY a JSON object with exactly two keys: "
    '"score" (integer 0-100) and "reason" (one sentence explaining the score). '
    "No markdown, no extra text."
)

SCORE_USER = """Candidate Profile:
- Most recent title: {most_recent_title}
- Seniority: {seniority_level}
- Years of experience: {years_experience}
- Skills: {skills}
- Target titles: {target_titles}

Job:
- Title: {job_title}
- Company: {company_name}
- Description (first 1500 chars): {job_description}

Return JSON: {{"score": <0-100>, "reason": "<one sentence>"}}"""


async def _score_one(
    client: AsyncOpenAI,
    profile: dict,
    job: dict,
    semaphore: asyncio.Semaphore,
) -> dict:
    """Score a single job. Returns job dict enriched with fit_score and fit_reason."""
    async with semaphore:
        try:
            resp = await client.chat.completions.create(
                model=settings.openai_model_score,
                messages=[
                    {"role": "system", "content": SCORE_SYSTEM},
                    {
                        "role": "user",
                        "content": SCORE_USER.format(
                            most_recent_title=profile.get("most_recent_title", ""),
                            seniority_level=profile.get("seniority_level", "Mid"),
                            years_experience=profile.get("years_experience", 0),
                            skills=", ".join(profile.get("skills", [])[:30]),
                            target_titles=", ".join(profile.get("target_titles", [])),
                            job_title=job.get("job_title", ""),
                            company_name=job.get("company_name", ""),
                            job_description=(job.get("job_description") or "")[:1500],
                        ),
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0.0,
                max_tokens=100,
            )
            raw = resp.choices[0].message.content
            result = json.loads(raw)
            score = max(0, min(100, int(result.get("score", 0))))
            reason = str(result.get("reason", ""))
        except Exception:
            score = 0
            reason = "Scoring unavailable"

    return {**job, "fit_score": score, "fit_reason": reason}


async def score_jobs(profile: dict, jobs: list[dict]) -> list[dict]:
    """
    Score all jobs concurrently (max 10 parallel calls to avoid rate limits).
    Returns jobs sorted by fit_score descending.
    """
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    semaphore = asyncio.Semaphore(10)

    tasks = [_score_one(client, profile, job, semaphore) for job in jobs]
    scored = await asyncio.gather(*tasks)

    return sorted(scored, key=lambda j: j["fit_score"], reverse=True)


def bucket_jobs(scored_jobs: list[dict], per_tier: int = 10) -> dict:
    """
    Bucket top (3 * per_tier) scored jobs into HIGH / MEDIUM / LOW tiers.
    Returns {"HIGH": [...], "MEDIUM": [...], "LOW": [...]}.
    """
    top = scored_jobs[: per_tier * 3]
    return {
        "HIGH": top[:per_tier],
        "MEDIUM": top[per_tier : per_tier * 2],
        "LOW": top[per_tier * 2 :],
    }
