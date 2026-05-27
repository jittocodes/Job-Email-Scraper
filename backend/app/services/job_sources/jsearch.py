"""
Fetch job listings from JSearch API (via RapidAPI).
JSearch aggregates LinkedIn, Indeed, Glassdoor and more.
"""
import httpx
from datetime import datetime, timezone
from typing import Optional
from app.core.config import get_settings

settings = get_settings()

JSEARCH_BASE = "https://jsearch.p.rapidapi.com/search"
HEADERS = {
    "X-RapidAPI-Key": "",   # set at call time
    "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
}


def _parse_posted_at(job: dict) -> Optional[datetime]:
    """Parse the posted timestamp from a JSearch job dict."""
    ts = job.get("job_posted_at_timestamp")
    if ts:
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc)
        except (ValueError, OSError):
            pass
    return None


def _map_job(job: dict) -> dict:
    """Normalize a JSearch result to our internal job dict format."""
    return {
        "job_url": job.get("job_apply_link") or job.get("job_google_link", ""),
        "job_title": job.get("job_title", ""),
        "company_name": job.get("employer_name", ""),
        "location": f"{job.get('job_city', '')} {job.get('job_country', '')}".strip(),
        "salary_range": _build_salary(job),
        "is_remote": job.get("job_is_remote", False),
        "job_description": (job.get("job_description") or "")[:4000],
        "source": "jsearch",
        "posted_at": _parse_posted_at(job),
    }


def _build_salary(job: dict) -> Optional[str]:
    min_s = job.get("job_min_salary")
    max_s = job.get("job_max_salary")
    period = job.get("job_salary_period", "year")
    if min_s and max_s:
        return f"${int(min_s):,}–${int(max_s):,} / {period}"
    if min_s:
        return f"${int(min_s):,}+ / {period}"
    return None


async def fetch_jobs(query: str, num_pages: int = 2) -> list[dict]:
    """
    Fetch up to num_pages * 10 jobs from JSearch matching `query`.
    Filters to jobs posted in the last 3 days.
    Returns a list of normalized job dicts.
    """
    if not settings.rapidapi_key:
        raise RuntimeError("RAPIDAPI_KEY is not configured")

    headers = {**HEADERS, "X-RapidAPI-Key": settings.rapidapi_key}
    jobs = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        for page in range(1, num_pages + 1):
            params = {
                "query": query,
                "page": str(page),
                "num_pages": "1",
                "date_posted": "3days",
                "employment_types": "FULLTIME,CONTRACTOR",
            }
            resp = await client.get(JSEARCH_BASE, headers=headers, params=params)
            resp.raise_for_status()
            data = resp.json()
            raw_jobs = data.get("data", [])
            if not raw_jobs:
                break
            for job in raw_jobs:
                mapped = _map_job(job)
                if mapped["job_url"]:
                    jobs.append(mapped)

    return jobs
