"""
Cold mail endpoints:

POST /coldmail/discover          — find HR contacts at a company (Apollo + cache)
POST /coldmail/draft             — generate email draft (GPT-4o)
PATCH /coldmail/{contact_id}/sent — mark contact as sent
GET  /coldmail/sent              — list all sent mails for history
"""
import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
import redis as redis_lib

from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import HRContact, ColdMailDraft, SentMail, JobResult, Resume
from app.services.apollo import search_contacts
from app.services.contact_filter import get_sent_emails, filter_contacts
from app.services.email_drafter import draft_email

router = APIRouter()
settings = get_settings()

DEFAULT_USER_ID = 1


def get_redis() -> redis_lib.Redis:
    return redis_lib.from_url(settings.redis_url, decode_responses=True)


def _apollo_cache_key(company: str) -> str:
    return f"apollo:{company.lower().strip()}"


# ─── Request/Response Models ──────────────────────────────────────────────────

class DiscoverRequest(BaseModel):
    company_name: str
    job_result_id: Optional[int] = None


class DraftRequest(BaseModel):
    hr_contact_id: int
    job_result_id: Optional[int] = None


class MarkSentRequest(BaseModel):
    cold_mail_draft_id: Optional[int] = None


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _contact_to_dict(c: HRContact) -> dict:
    return {
        "id": c.id,
        "contact_name": c.contact_name,
        "contact_title": c.contact_title,
        "email": c.email,
        "company_name": c.company_name,
        "linkedin_url": c.linkedin_url,
        "found_at": c.found_at.isoformat(),
    }


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/discover", status_code=status.HTTP_200_OK)
async def discover_contacts(
    req: DiscoverRequest,
    db: Session = Depends(get_db),
):
    """
    Find HR contacts at a company using Apollo.io (with 24hr Redis cache).
    Filters out contacts whose email has already been sent to.
    Saves new contacts to hr_contacts table.
    """
    company = req.company_name.strip()
    if not company:
        raise HTTPException(status_code=400, detail="company_name is required")

    cache_key = _apollo_cache_key(company)
    cached_contacts: list[dict] = []

    # ── Check Redis cache ──────────────────────────────────────────────────
    try:
        r = get_redis()
        cached = r.get(cache_key)
        if cached:
            cached_contacts = json.loads(cached)
    except Exception:
        pass

    # ── Fetch from Apollo if not cached ───────────────────────────────────
    if not cached_contacts:
        try:
            raw_contacts = await search_contacts(company)
        except RuntimeError as e:
            raise HTTPException(status_code=503, detail=str(e))
        except Exception as e:
            raise HTTPException(
                status_code=503,
                detail=f"Contact discovery failed. Please try again. ({str(e)})",
            )

        # Cache results
        try:
            r = get_redis()
            r.setex(cache_key, settings.apollo_cache_ttl_seconds, json.dumps(raw_contacts))
        except Exception:
            pass

        cached_contacts = raw_contacts

    # ── Filter sent contacts ───────────────────────────────────────────────
    sent_emails = get_sent_emails(db, DEFAULT_USER_ID)
    filtered = filter_contacts(cached_contacts, sent_emails)

    # ── Upsert contacts into hr_contacts table ────────────────────────────
    saved: list[dict] = []
    for c in filtered:
        email = c.get("email", "")
        existing = (
            db.query(HRContact)
            .filter(HRContact.user_id == DEFAULT_USER_ID, HRContact.email == email)
            .first()
        )
        if existing:
            saved.append(_contact_to_dict(existing))
        else:
            new_contact = HRContact(
                user_id=DEFAULT_USER_ID,
                company_name=c.get("company_name") or company,
                contact_name=c.get("contact_name", ""),
                contact_title=c.get("contact_title"),
                email=email,
                linkedin_url=c.get("linkedin_url"),
                source="apollo",
            )
            db.add(new_contact)
            db.flush()
            saved.append(_contact_to_dict(new_contact))

    db.commit()

    return {
        "company_name": company,
        "job_result_id": req.job_result_id,
        "contacts": saved,
        "total": len(saved),
    }


@router.post("/draft", status_code=status.HTTP_200_OK)
async def generate_draft(
    req: DraftRequest,
    db: Session = Depends(get_db),
):
    """
    Generate a personalized cold email draft using GPT-4o.
    If job_result_id is provided, uses the job description for context.
    """
    # Load HR contact
    contact = db.get(HRContact, req.hr_contact_id)
    if not contact or contact.user_id != DEFAULT_USER_ID:
        raise HTTPException(status_code=404, detail="HR contact not found")

    # Load resume profile
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == DEFAULT_USER_ID)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )
    if not resume or not resume.parsed_profile:
        raise HTTPException(status_code=400, detail="No resume profile found. Upload a resume first.")

    # Load job if provided
    job = None
    if req.job_result_id:
        job = db.get(JobResult, req.job_result_id)

    # Generate draft
    try:
        subject, body = await draft_email(
            profile=resume.parsed_profile,
            contact_name=contact.contact_name,
            contact_title=contact.contact_title or "",
            company_name=contact.company_name,
            job_title=job.job_title if job else None,
            job_description=job.job_description if job else None,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=f"Draft generation failed. Please try again. ({str(e)})")

    # Upsert draft (one draft per user+contact pair)
    existing_draft = (
        db.query(ColdMailDraft)
        .filter(
            ColdMailDraft.user_id == DEFAULT_USER_ID,
            ColdMailDraft.hr_contact_id == req.hr_contact_id,
        )
        .first()
    )

    if existing_draft:
        existing_draft.subject = subject
        existing_draft.body = body
        existing_draft.job_result_id = req.job_result_id
        existing_draft.is_job_linked = req.job_result_id is not None
        existing_draft.draft_created_at = datetime.now(tz=timezone.utc)
        db.flush()
        draft_id = existing_draft.id
    else:
        draft = ColdMailDraft(
            user_id=DEFAULT_USER_ID,
            hr_contact_id=req.hr_contact_id,
            job_result_id=req.job_result_id,
            subject=subject,
            body=body,
            is_job_linked=req.job_result_id is not None,
        )
        db.add(draft)
        db.flush()
        draft_id = draft.id

    db.commit()

    return {
        "draft_id": draft_id,
        "hr_contact_id": req.hr_contact_id,
        "job_result_id": req.job_result_id,
        "is_job_linked": req.job_result_id is not None,
        "subject": subject,
        "body": body,
        "note": None if req.job_result_id else "This draft is based on your profile only — no specific job description was used.",
    }


@router.patch("/{hr_contact_id}/sent", status_code=status.HTTP_200_OK)
def mark_sent(
    hr_contact_id: int,
    req: MarkSentRequest,
    db: Session = Depends(get_db),
):
    """Mark a cold mail as sent. Permanently excludes this contact from future discovery."""
    contact = db.get(HRContact, hr_contact_id)
    if not contact or contact.user_id != DEFAULT_USER_ID:
        raise HTTPException(status_code=404, detail="HR contact not found")

    # Check not already sent
    already_sent = (
        db.query(SentMail)
        .filter(SentMail.user_id == DEFAULT_USER_ID, SentMail.hr_contact_id == hr_contact_id)
        .first()
    )
    if already_sent:
        return {"id": already_sent.id, "already_sent": True, "sent_at": already_sent.sent_at.isoformat()}

    sent = SentMail(
        user_id=DEFAULT_USER_ID,
        hr_contact_id=hr_contact_id,
        cold_mail_draft_id=req.cold_mail_draft_id,
    )
    db.add(sent)
    db.commit()
    db.refresh(sent)

    # Invalidate Apollo cache so this contact is filtered on next discovery
    try:
        r = get_redis()
        r.delete(_apollo_cache_key(contact.company_name))
    except Exception:
        pass

    return {
        "id": sent.id,
        "hr_contact_id": hr_contact_id,
        "sent_at": sent.sent_at.isoformat(),
    }


@router.get("/sent")
def get_sent_mails(db: Session = Depends(get_db)):
    """Return all sent mails with contact + draft info, newest first."""
    rows = (
        db.query(SentMail)
        .filter(SentMail.user_id == DEFAULT_USER_ID)
        .order_by(SentMail.sent_at.desc())
        .all()
    )

    result = []
    for row in rows:
        contact = db.get(HRContact, row.hr_contact_id)
        draft = db.get(ColdMailDraft, row.cold_mail_draft_id) if row.cold_mail_draft_id else None
        result.append({
            "id": row.id,
            "sent_at": row.sent_at.isoformat(),
            "contact_name": contact.contact_name if contact else "",
            "contact_title": contact.contact_title if contact else "",
            "company_name": contact.company_name if contact else "",
            "email": contact.email if contact else "",
            "draft_subject": draft.subject if draft else "",
        })

    return result
