# 🎯 AutoApply Jobs

An AI-powered job hunting tool that matches your resume against live job postings, discovers HR contacts, and generates personalized cold emails — all in one place.

---

## Features

- **📄 Resume Parsing** — Upload PDF or DOCX; GPT-4o extracts skills, titles, experience
- **🔍 Job Search** — Real job links from JSearch (LinkedIn+Indeed) + Remotive, last 48 hours only
- **🏆 Fit Scoring** — GPT-4o-mini scores each job 0–100; auto-bucketed into High/Medium/Low tiers of 10
- **✅ Applied Tracking** — Mark jobs as applied; they never appear in future searches
- **📧 Cold Mail** — Apollo.io HR contact discovery; GPT-4o drafts personalized emails
- **🚫 Sent Tracking** — Mark contacts as sent; they're permanently excluded from future discovery

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (WSL2 backend on Windows)
- API keys for:
  - [OpenAI](https://platform.openai.com/api-keys) — GPT-4o for resume parsing + email drafting
  - [JSearch via RapidAPI](https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch) — job data (500 free requests/month)
  - [Apollo.io](https://developer.apollo.io/) — HR contact discovery (10,000 free credits/month)

---

## Setup

### 1. Clone and configure

```bash
git clone <repo-url>
cd AutoApplyJobs

# Copy the example env file and fill in your API keys
cp .env.example .env
```

Edit `.env` and replace the placeholder values:

```env
OPENAI_API_KEY=sk-...
RAPIDAPI_KEY=your_jsearch_key
APOLLO_API_KEY=your_apollo_key
```

The database and Redis URLs are pre-configured for Docker and don't need changes.

### 2. Start everything

```bash
docker compose up --build
```

This starts four containers:
- `autoapply-postgres` — PostgreSQL 15 (schema auto-migrated on backend startup)
- `autoapply-redis` — Redis 7 (job search cache + contact cache)
- `autoapply-backend` — FastAPI on port 8000
- `autoapply-frontend` — Streamlit on port 8501

### 3. Open the app

**→ http://localhost:8501**

API docs (Swagger UI): http://localhost:8000/docs

---

## Usage

### 📄 Profile Page

1. Upload your resume (PDF or DOCX, max 5MB)
2. GPT-4o extracts your skills, job titles, seniority, and professional summary
3. Your profile is saved and used for all job searches and email drafts

### 🔍 Job Search Page

1. Click **Search New Jobs** — takes ~30 seconds (API calls + concurrent scoring)
2. Results appear in three expandable sections:
   - 🟢 **High Fit** — top 10 matches
   - 🟡 **Medium Fit** — next 10
   - 🔴 **Low Fit** — bottom 10
3. Each card shows: title, company, location, salary, remote status, fit score, reason
4. **Applied ✓** — marks the job as applied (won't appear in future searches)
5. **Find HR →** — jumps to Cold Mail page pre-filled with the company and job context

### 📧 Cold Mail Page

**From a job result** (via "Find HR →"):
- Company and job context are pre-filled
- Contacts found via Apollo.io
- Draft emails reference the specific role

**Direct search**:
- Type any company name → Find Contacts
- Open-application style draft is generated

For each contact:
- Click **✉️ Draft Email** → GPT-4o generates subject + body
- Edit the draft inline
- Click the copy icon on the code block to copy the full email
- Click **✅ Mark Sent** → contact permanently excluded from future searches

### 📊 History Page

- **Applied Jobs** — all jobs you've marked applied, with original links
- **Sent Emails** — all contacts you've marked sent, with the subject line used

---

## Architecture

```
docker-compose.yml
├── postgres:15      ← persistent named volume (autoapply-postgres-data)
├── redis:7          ← search cache (2hr TTL) + contact cache (24hr TTL)
├── backend          ← FastAPI + SQLAlchemy + Alembic
│   └── /app/        ← auto-migrated on startup, seeds User(id=1)
└── frontend         ← Streamlit multi-page app
    └── calls backend HTTP API (no direct DB access)
```

**Tech stack:** Python 3.12 · FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL 15 · Redis 7 · OpenAI SDK · Streamlit · uv · Docker Compose

---

## Data & Privacy

- All data is stored locally in your Docker volume
- Your resume text and email drafts never leave your machine (except OpenAI API calls)
- No accounts, no cloud storage, no telemetry

---

## Stopping

```bash
docker compose down          # stop containers, keep data
docker compose down -v       # stop containers AND delete all data (fresh start)
```

---

## Quota Management

| Service | Free Tier | Usage per Search |
|---------|-----------|-----------------|
| JSearch (RapidAPI) | 500 req/month | ~2–6 requests |
| Apollo.io | 10,000 credits/month | ~5–15 credits |
| OpenAI | Pay per use | ~$0.05–0.15 |
| Remotive | Unlimited | Free |

The app caches job results (2hr) and Apollo contacts (24hr) to minimize API usage.
