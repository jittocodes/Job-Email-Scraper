## Why

Job hunting as a Data/AI Engineer is time-intensive and fragmented — finding relevant roles, researching HR contacts, and writing personalized outreach all happen across disconnected tools. This tool unifies the entire workflow: upload a resume once, get ranked job matches from live postings (last 48 hours only), find HR contacts at target companies, and generate ready-to-send cold emails — all while tracking what you've already applied to and who you've already contacted.

## What Changes

- New web application (does not modify any existing codebase — greenfield build)
- Resume upload and AI-powered skill extraction using OpenAI GPT-4o
- Live job search against JSearch (LinkedIn/Indeed) + Remotive APIs, filtered to last 2 days
- AI fit scoring (0-100) bucketed into High / Medium / Low tiers (10 jobs each)
- Apollo.io-powered HR contact discovery per company
- AI-drafted cold email generation (resume + job context + HR name)
- PostgreSQL-backed tracking: applied jobs and sent cold mails are permanently excluded from future results
- Fully containerized via Docker Compose (Postgres, Redis, FastAPI backend, Streamlit frontend)
- Python environment managed with `uv`

## Capabilities

### New Capabilities

- `resume-ingestion`: Upload PDF/DOCX resume, extract structured profile (skills, titles, years of experience) via GPT-4o, persist for use across all other capabilities
- `job-search`: Search JSearch + Remotive APIs for roles matching the resume profile, filter to last 48 hours, score fit via GPT-4o-mini, bucket into High/Medium/Low tiers of 10 each
- `applied-jobs-tracking`: Mark a job as applied; persist to DB so that job URL is permanently excluded from future searches for this user
- `cold-mail-discovery`: Given a company name (from a job result or entered manually), query Apollo.io for HR/Recruiting contacts, cache results, exclude previously contacted people
- `cold-mail-drafting`: Generate personalized cold email drafts using OpenAI GPT-4o, combining resume profile + optional job description + HR contact name/title
- `sent-mail-tracking`: Mark a cold mail as sent; persist to DB so that HR contact is permanently excluded from future contact discovery results

### Modified Capabilities

*(None — this is a greenfield project)*

## Impact

- **New dependencies**: FastAPI, Streamlit, SQLAlchemy, Alembic, OpenAI SDK, httpx, python-docx, PyMuPDF, redis-py, uv
- **External APIs**: JSearch via RapidAPI (API key required), Remotive (free/no key), Apollo.io (API key required), OpenAI (API key required)
- **Infrastructure**: Docker Compose stack — PostgreSQL 15, Redis 7, FastAPI backend container, Streamlit frontend container
- **Data**: All data is local/self-hosted; no cloud database; resume text and email drafts stored in local Postgres volume
- **Personal use scope**: Single-user, no authentication system; API keys stored in `.env` file; DB schema includes `user_id` for future multi-user migration without breaking changes
