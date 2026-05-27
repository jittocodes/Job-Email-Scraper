"""initial_schema

Revision ID: 31ae5972ebd9
Revises:
Create Date: 2026-05-28

Creates all tables for the AutoApply Jobs tool:
  users, resumes, job_searches, job_results, hr_contacts,
  cold_mail_drafts, sent_mails
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision: str = "31ae5972ebd9"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── users ────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_users_id", "users", ["id"])

    # ── resumes ──────────────────────────────────────────────────────────
    op.create_table(
        "resumes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("parsed_profile", postgresql.JSONB(), nullable=True),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_resumes_id", "resumes", ["id"])
    op.create_index("ix_resumes_user_id", "resumes", ["user_id"])

    # ── job_searches ─────────────────────────────────────────────────────
    op.create_table(
        "job_searches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("resume_id", sa.Integer(), sa.ForeignKey("resumes.id"), nullable=False),
        sa.Column(
            "searched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("query_used", sa.Text(), nullable=True),
    )
    op.create_index("ix_job_searches_id", "job_searches", ["id"])
    op.create_index("ix_job_searches_user_id", "job_searches", ["user_id"])

    # ── job_results ──────────────────────────────────────────────────────
    op.create_table(
        "job_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("search_id", sa.Integer(), sa.ForeignKey("job_searches.id"), nullable=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("job_url", sa.String(2048), nullable=False),
        sa.Column("job_title", sa.String(500), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("salary_range", sa.String(255), nullable=True),
        sa.Column("is_remote", sa.Boolean(), nullable=True),
        sa.Column("job_description", sa.Text(), nullable=True),
        sa.Column("fit_score", sa.Float(), nullable=True),
        sa.Column("fit_tier", sa.String(10), nullable=True),
        sa.Column("fit_reason", sa.Text(), nullable=True),
        sa.Column("source", sa.String(50), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("is_applied", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "job_url", name="uq_job_results_user_url"),
    )
    op.create_index("ix_job_results_id", "job_results", ["id"])
    op.create_index("ix_job_results_user_id", "job_results", ["user_id"])

    # ── hr_contacts ──────────────────────────────────────────────────────
    op.create_table(
        "hr_contacts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("contact_name", sa.String(255), nullable=False),
        sa.Column("contact_title", sa.String(255), nullable=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("linkedin_url", sa.String(1024), nullable=True),
        sa.Column("source", sa.String(50), nullable=False, server_default="apollo"),
        sa.Column(
            "found_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("user_id", "email", name="uq_hr_contacts_user_email"),
    )
    op.create_index("ix_hr_contacts_id", "hr_contacts", ["id"])
    op.create_index("ix_hr_contacts_user_id", "hr_contacts", ["user_id"])
    op.create_index("ix_hr_contacts_company_name", "hr_contacts", ["company_name"])

    # ── cold_mail_drafts ─────────────────────────────────────────────────
    op.create_table(
        "cold_mail_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("hr_contact_id", sa.Integer(), sa.ForeignKey("hr_contacts.id"), nullable=False),
        sa.Column("job_result_id", sa.Integer(), sa.ForeignKey("job_results.id"), nullable=True),
        sa.Column("subject", sa.String(500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("is_job_linked", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "draft_created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_cold_mail_drafts_id", "cold_mail_drafts", ["id"])
    op.create_index("ix_cold_mail_drafts_user_id", "cold_mail_drafts", ["user_id"])

    # ── sent_mails ───────────────────────────────────────────────────────
    op.create_table(
        "sent_mails",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("hr_contact_id", sa.Integer(), sa.ForeignKey("hr_contacts.id"), nullable=False),
        sa.Column(
            "cold_mail_draft_id",
            sa.Integer(),
            sa.ForeignKey("cold_mail_drafts.id"),
            nullable=True,
        ),
        sa.Column(
            "sent_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_sent_mails_id", "sent_mails", ["id"])
    op.create_index("ix_sent_mails_user_id", "sent_mails", ["user_id"])


def downgrade() -> None:
    op.drop_table("sent_mails")
    op.drop_table("cold_mail_drafts")
    op.drop_table("hr_contacts")
    op.drop_table("job_results")
    op.drop_table("job_searches")
    op.drop_table("resumes")
    op.drop_table("users")
