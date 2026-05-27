"""
Fetch remote job listings from Remotive API (free, no key required).
"""
import httpx
from datetime import datetime, timezone, timedelta
from typing import Optional

REMOTIVE_BASE = "https://remotive.com/api/remote-jobs"
# Jobs to treat as "data/AI relevant"
RELEVANT_CATEGORIES = {
    "data",
    "software-dev",
    "devops-sysadmin",
    "machine-learning",
    "ai",
}


def _parse_posted_at(iso_str: str) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def _is_recent(posted_at: Optional[datetime], days: int = 2) -> bool:
    if not posted_at:
        return False
    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=days)
    return posted_at >= cutoff


def _map_job(job: dict) -> dict:
    return {
        "job_url": job.get("url", ""),
        "job_title": job.get("title", ""),
        "company_name": job.get("company_name", ""),
        "location": job.get("candidate_required_location", "Remote"),
        "salary_range": job.get("salary") or None,
        "is_remote": True,
        "job_description": (job.get("description") or "")[:4000],
        "source": "remotive",
        "posted_at": _parse_posted_at(job.get("publication_date", "")),
    }


async def fetch_jobs(search_term: str) -> list[dict]:
    """
    Fetch remote jobs from Remotive matching search_term,
    filtered to the last 48 hours.
    """
    params = {"search": search_term, "limit": 50}

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(REMOTIVE_BASE, params=params)
        resp.raise_for_status()
        data = resp.json()

    jobs = []
    for job in data.get("jobs", []):
        mapped = _map_job(job)
        if mapped["job_url"] and _is_recent(mapped["posted_at"], days=2):
            jobs.append(mapped)

    return jobs
