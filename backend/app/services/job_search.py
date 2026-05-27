"""
Orchestrate job search: fetch → deduplicate → exclude applied → score → bucket.
"""
import asyncio
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.models import JobResult
from app.services.job_sources import jsearch, remotive
from app.services.job_scorer import score_jobs, bucket_jobs

settings = get_settings()


def _get_applied_urls(db: Session, user_id: int) -> set[str]:
    """Return the set of job URLs the user has already applied to."""
    rows = (
        db.query(JobResult.job_url)
        .filter(JobResult.user_id == user_id, JobResult.is_applied == True)  # noqa: E712
        .all()
    )
    return {r.job_url for r in rows}


def _deduplicate(jobs: list[dict]) -> list[dict]:
    """Remove duplicate job URLs, keeping first occurrence."""
    seen = set()
    unique = []
    for job in jobs:
        url = job.get("job_url", "")
        if url and url not in seen:
            seen.add(url)
            unique.append(job)
    return unique


async def run_job_search(
    profile: dict,
    db: Session,
    user_id: int,
) -> dict:
    """
    Full search pipeline:
    1. Build search queries from profile
    2. Fetch from JSearch + Remotive concurrently
    3. Deduplicate by URL
    4. Exclude already-applied URLs
    5. Score concurrently with GPT-4o-mini
    6. Bucket into HIGH/MEDIUM/LOW

    Returns {"HIGH": [...], "MEDIUM": [...], "LOW": [...], "total_found": int}
    """
    # Build queries from target titles
    target_titles = profile.get("target_titles", []) or ["data engineer", "ai engineer"]
    queries = target_titles[:3]  # max 3 queries to stay within quota

    # Fetch from both sources concurrently
    fetch_tasks = []
    for q in queries:
        fetch_tasks.append(jsearch.fetch_jobs(q, num_pages=2))
        fetch_tasks.append(remotive.fetch_jobs(q))

    results = await asyncio.gather(*fetch_tasks, return_exceptions=True)

    all_jobs: list[dict] = []
    for r in results:
        if isinstance(r, list):
            all_jobs.extend(r)

    # Deduplicate
    all_jobs = _deduplicate(all_jobs)

    # Exclude applied
    applied_urls = _get_applied_urls(db, user_id)
    all_jobs = [j for j in all_jobs if j["job_url"] not in applied_urls]

    total_found = len(all_jobs)

    # Limit to candidate count for scoring (top N by recency)
    candidates = all_jobs[: settings.job_search_candidate_count]

    # Score concurrently
    scored = await score_jobs(profile, candidates)

    # Bucket
    buckets = bucket_jobs(scored, per_tier=settings.job_results_per_tier)
    buckets["total_found"] = total_found

    return buckets
