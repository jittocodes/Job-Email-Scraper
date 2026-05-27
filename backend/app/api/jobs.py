"""
Job search and applied-jobs tracking endpoints.

POST /jobs/search        — trigger search, save results, cache in Redis
GET  /jobs/results       — return latest cached/DB results
PATCH /jobs/{id}/apply   — mark a job as applied
GET  /jobs/applied       — return all applied jobs for history page
"""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import redis as redis_lib

from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import Resume, JobResult, JobSearch
from app.services.job_search import run_job_search

router = APIRouter()
settings = get_settings()

DEFAULT_USER_ID = 1
CACHE_KEY = f"job_results:user:{DEFAULT_USER_ID}"


def get_redis() -> redis_lib.Redis:
    return redis_lib.from_url(settings.redis_url, decode_responses=True)


def _job_to_dict(job: JobResult) -> dict:
    return {
        "id": job.id,
        "job_url": job.job_url,
        "job_title": job.job_title,
        "company_name": job.company_name,
        "location": job.location,
        "salary_range": job.salary_range,
        "is_remote": job.is_remote,
        "fit_score": job.fit_score,
        "fit_tier": job.fit_tier,
        "fit_reason": job.fit_reason,
        "source": job.source,
        "posted_at": job.posted_at.isoformat() if job.posted_at else None,
        "is_applied": job.is_applied,
        "applied_at": job.applied_at.isoformat() if job.applied_at else None,
    }


@router.post("/search", status_code=status.HTTP_200_OK)
async def search_jobs(
    db: Session = Depends(get_db),
):
    """
    Run a fresh job search using the latest resume profile.
    Saves results to DB, caches in Redis for 2 hours.
    Returns 30 jobs in HIGH/MEDIUM/LOW tiers.
    """
    # Get latest resume
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == DEFAULT_USER_ID)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    if not resume or not resume.parsed_profile:
        raise HTTPException(
            status_code=400,
            detail="No resume profile found. Please upload a resume first.",
        )

    profile = resume.parsed_profile

    # Run search pipeline
    try:
        buckets = await run_job_search(profile, db, DEFAULT_USER_ID)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    # Create a JobSearch record
    search_record = JobSearch(
        user_id=DEFAULT_USER_ID,
        resume_id=resume.id,
        query_used=", ".join(profile.get("target_titles", [])),
    )
    db.add(search_record)
    db.flush()

    # Save / upsert JobResult rows
    all_tiers = {
        "HIGH": buckets.get("HIGH", []),
        "MEDIUM": buckets.get("MEDIUM", []),
        "LOW": buckets.get("LOW", []),
    }

    saved_results: dict[str, list] = {"HIGH": [], "MEDIUM": [], "LOW": []}

    for tier, jobs in all_tiers.items():
        for job in jobs:
            # Upsert by (user_id, job_url)
            existing = (
                db.query(JobResult)
                .filter(
                    JobResult.user_id == DEFAULT_USER_ID,
                    JobResult.job_url == job["job_url"],
                )
                .first()
            )
            if existing:
                # Update score/tier if refreshed
                existing.fit_score = job.get("fit_score")
                existing.fit_tier = tier
                existing.fit_reason = job.get("fit_reason")
                existing.search_id = search_record.id
                db.flush()
                if not existing.is_applied:
                    saved_results[tier].append(_job_to_dict(existing))
            else:
                jr = JobResult(
                    search_id=search_record.id,
                    user_id=DEFAULT_USER_ID,
                    job_url=job["job_url"],
                    job_title=job["job_title"],
                    company_name=job["company_name"],
                    location=job.get("location"),
                    salary_range=job.get("salary_range"),
                    is_remote=job.get("is_remote"),
                    job_description=job.get("job_description"),
                    fit_score=job.get("fit_score"),
                    fit_tier=tier,
                    fit_reason=job.get("fit_reason"),
                    source=job.get("source"),
                    posted_at=job.get("posted_at"),
                )
                db.add(jr)
                db.flush()
                saved_results[tier].append(_job_to_dict(jr))

    db.commit()

    response = {
        "searched_at": datetime.now(tz=timezone.utc).isoformat(),
        "total_found": buckets.get("total_found", 0),
        "results": saved_results,
    }

    # Cache in Redis
    try:
        r = get_redis()
        r.setex(CACHE_KEY, settings.job_cache_ttl_seconds, json.dumps(response, default=str))
    except Exception:
        pass  # cache failure is non-fatal

    return response


@router.get("/results")
def get_results(db: Session = Depends(get_db)):
    """
    Return latest job results from Redis cache, or from DB if cache expired.
    """
    # Try cache first
    try:
        r = get_redis()
        cached = r.get(CACHE_KEY)
        if cached:
            return json.loads(cached)
    except Exception:
        pass

    # Fallback: latest search from DB
    latest_search = (
        db.query(JobSearch)
        .filter(JobSearch.user_id == DEFAULT_USER_ID)
        .order_by(JobSearch.searched_at.desc())
        .first()
    )

    if not latest_search:
        return {"searched_at": None, "total_found": 0, "results": {"HIGH": [], "MEDIUM": [], "LOW": []}}

    results: dict[str, list] = {"HIGH": [], "MEDIUM": [], "LOW": []}
    jobs = (
        db.query(JobResult)
        .filter(
            JobResult.search_id == latest_search.id,
            JobResult.is_applied == False,  # noqa: E712
        )
        .all()
    )
    for job in jobs:
        tier = job.fit_tier or "LOW"
        if tier in results:
            results[tier].append(_job_to_dict(job))

    return {
        "searched_at": latest_search.searched_at.isoformat(),
        "total_found": sum(len(v) for v in results.values()),
        "results": results,
    }


@router.patch("/{job_result_id}/apply", status_code=status.HTTP_200_OK)
def mark_applied(job_result_id: int, db: Session = Depends(get_db)):
    """Mark a job as applied. Permanent action."""
    job = db.get(JobResult, job_result_id)
    if not job or job.user_id != DEFAULT_USER_ID:
        raise HTTPException(status_code=404, detail="Job not found")

    job.is_applied = True
    job.applied_at = datetime.now(tz=timezone.utc)
    db.commit()

    # Update Redis cache: remove this job from cached results
    try:
        r = get_redis()
        # Also add to applied set for fast exclusion
        r.sadd(f"applied_urls:user:{DEFAULT_USER_ID}", job.job_url)
    except Exception:
        pass

    return {"id": job.id, "is_applied": True, "applied_at": job.applied_at.isoformat()}


@router.get("/applied")
def get_applied_jobs(db: Session = Depends(get_db)):
    """Return all applied jobs, newest first."""
    jobs = (
        db.query(JobResult)
        .filter(JobResult.user_id == DEFAULT_USER_ID, JobResult.is_applied == True)  # noqa: E712
        .order_by(JobResult.applied_at.desc())
        .all()
    )
    return [_job_to_dict(j) for j in jobs]
