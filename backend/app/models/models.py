"""
SQLAlchemy ORM models.
All user-facing tables include user_id for future multi-user support.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    BigInteger, Boolean, DateTime, Float, ForeignKey,
    Integer, String, Text, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ─── Users ──────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    resumes: Mapped[list["Resume"]] = relationship(back_populates="user")
    job_results: Mapped[list["JobResult"]] = relationship(back_populates="user")
    hr_contacts: Mapped[list["HRContact"]] = relationship(back_populates="user")
    cold_mail_drafts: Mapped[list["ColdMailDraft"]] = relationship(back_populates="user")
    sent_mails: Mapped[list["SentMail"]] = relationship(back_populates="user")


# ─── Resumes ─────────────────────────────────────────────────────────────────

class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_profile: Mapped[dict] = mapped_column(JSONB, nullable=True)
    # parsed_profile shape:
    # {
    #   "skills": [...],
    #   "job_titles": [...],
    #   "target_titles": [...],
    #   "years_experience": 5,
    #   "most_recent_title": "...",
    #   "summary": "..."
    # }
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="resumes")


# ─── Job Searches ─────────────────────────────────────────────────────────────

class JobSearch(Base):
    __tablename__ = "job_searches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    resume_id: Mapped[int] = mapped_column(Integer, ForeignKey("resumes.id"), nullable=False)
    searched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    query_used: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    results: Mapped[list["JobResult"]] = relationship(back_populates="search")


# ─── Job Results ──────────────────────────────────────────────────────────────

class JobResult(Base):
    __tablename__ = "job_results"
    __table_args__ = (
        UniqueConstraint("user_id", "job_url", name="uq_job_results_user_url"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    search_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("job_searches.id"), nullable=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    job_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    job_title: Mapped[str] = mapped_column(String(500), nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    salary_range: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_remote: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    job_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    fit_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fit_tier: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)   # HIGH / MEDIUM / LOW
    fit_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)     # jsearch / remotive
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    is_applied: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="job_results")
    search: Mapped[Optional["JobSearch"]] = relationship(back_populates="results")
    cold_mail_drafts: Mapped[list["ColdMailDraft"]] = relationship(back_populates="job_result")


# ─── HR Contacts ──────────────────────────────────────────────────────────────

class HRContact(Base):
    __tablename__ = "hr_contacts"
    __table_args__ = (
        UniqueConstraint("user_id", "email", name="uq_hr_contacts_user_email"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    contact_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    source: Mapped[str] = mapped_column(String(50), default="apollo")
    found_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="hr_contacts")
    cold_mail_drafts: Mapped[list["ColdMailDraft"]] = relationship(back_populates="hr_contact")
    sent_mails: Mapped[list["SentMail"]] = relationship(back_populates="hr_contact")


# ─── Cold Mail Drafts ─────────────────────────────────────────────────────────

class ColdMailDraft(Base):
    __tablename__ = "cold_mail_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    hr_contact_id: Mapped[int] = mapped_column(Integer, ForeignKey("hr_contacts.id"), nullable=False)
    job_result_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("job_results.id"), nullable=True
    )

    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_job_linked: Mapped[bool] = mapped_column(Boolean, default=False)

    draft_created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="cold_mail_drafts")
    hr_contact: Mapped["HRContact"] = relationship(back_populates="cold_mail_drafts")
    job_result: Mapped[Optional["JobResult"]] = relationship(back_populates="cold_mail_drafts")
    sent_mail: Mapped[Optional["SentMail"]] = relationship(back_populates="draft", uselist=False)


# ─── Sent Mails ───────────────────────────────────────────────────────────────

class SentMail(Base):
    __tablename__ = "sent_mails"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    hr_contact_id: Mapped[int] = mapped_column(Integer, ForeignKey("hr_contacts.id"), nullable=False)
    cold_mail_draft_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("cold_mail_drafts.id"), nullable=True
    )

    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="sent_mails")
    hr_contact: Mapped["HRContact"] = relationship(back_populates="sent_mails")
    draft: Mapped[Optional["ColdMailDraft"]] = relationship(back_populates="sent_mail")
