## 1. Project Scaffold & Infrastructure

- [x] 1.1 Initialize project with `uv init` and create `pyproject.toml` with all backend dependencies (FastAPI, uvicorn, SQLAlchemy, alembic, psycopg2-binary, redis, openai, httpx, python-multipart, python-docx, pymupdf, pydantic-settings)
- [ ] 1.2 Create `docker-compose.yml` with four services: `postgres` (postgres:15, named volume), `redis` (redis:7), `backend` (FastAPI), `frontend` (Streamlit), all on a shared `app-network`
- [ ] 1.3 Write `backend/Dockerfile` using `uv pip sync uv.lock` for deterministic installs
- [ ] 1.4 Write `frontend/Dockerfile` for Streamlit app
- [ ] 1.5 Create `.env.example` with all required keys: `OPENAI_API_KEY`, `RAPIDAPI_KEY` (JSearch), `APOLLO_API_KEY`, `POSTGRES_URL`, `REDIS_URL`
- [ ] 1.6 Create `backend/core/config.py` using pydantic-settings to load and validate env vars on startup
- [ ] 1.7 Verify `docker compose up --build` starts all four containers without errors

## 2. Database Schema & Migrations

- [ ] 2.1 Initialize Alembic in `backend/` with `alembic init alembic`
- [ ] 2.2 Create SQLAlchemy models: `User`, `Resume`, `JobSearch`, `JobResult`, `HRContact`, `ColdMailDraft`, `SentMail`
- [ ] 2.3 Add `user_id` FK to all tables that will eventually be multi-user (`resumes`, `job_results`, `hr_contacts`, `cold_mail_drafts`, `sent_mails`)
- [ ] 2.4 Write initial Alembic migration creating all tables and indexes (`job_url` unique per user, email unique per user in `sent_mails`)
- [ ] 2.5 Add startup event in FastAPI that runs `alembic upgrade head` and seeds default `User(id=1)` if not exists
- [ ] 2.6 Verify migration runs cleanly on fresh Postgres container

## 3. Resume Ingestion

- [ ] 3.1 Create `backend/api/resume.py` with `POST /resume/upload` endpoint accepting PDF and DOCX files up to 5MB
- [ ] 3.2 Implement file type and size validation; return 400 with clear error messages for invalid files
- [ ] 3.3 Implement `backend/services/resume_parser.py` — extract raw text from PDF (PyMuPDF) and DOCX (python-docx)
- [ ] 3.4 Implement `backend/services/profile_extractor.py` — GPT-4o call with structured JSON output (skills list, job titles, years experience, most recent title, professional summary)
- [ ] 3.5 Implement `GET /resume/profile` endpoint to return the latest saved profile for the default user
- [ ] 3.6 Save extracted profile (raw text + structured JSON) to `resumes` table via `POST /resume/upload`
- [ ] 3.7 Test: upload a real PDF resume and verify all profile fields are populated in DB

## 4. Job Search & Fit Scoring

- [ ] 4.1 Create `backend/services/job_sources/jsearch.py` — query JSearch RapidAPI with `date_posted=3days`, return list of job dicts (title, company, url, description, location, salary, posted_at)
- [ ] 4.2 Create `backend/services/job_sources/remotive.py` — query Remotive API, filter to last 48 hours, return same job dict format
- [ ] 4.3 Create `backend/services/job_scorer.py` — async concurrent GPT-4o-mini scoring: send resume JSON + job description, receive `{score: int, reason: str}` per job
- [ ] 4.4 Create `backend/services/job_search.py` — orchestrate: fetch 50 from JSearch + Remotive, deduplicate by URL, exclude applied URLs (DB lookup), score concurrently, sort by score, bucket into H/M/L tiers of 10
- [ ] 4.5 Create `backend/api/jobs.py` with `POST /jobs/search` endpoint (triggers search, saves results to `job_results` table, caches in Redis 2hr, returns 30 results)
- [ ] 4.6 Create `GET /jobs/results` endpoint returning latest cached results for the default user
- [ ] 4.7 Test: run a search for "data engineer" + "ai engineer", verify 30 results returned with scores and tier labels, all posted within 48 hours

## 5. Applied Jobs Tracking

- [ ] 5.1 Create `PATCH /jobs/{job_result_id}/apply` endpoint — sets `is_applied=true`, `applied_at=now()` in `job_results`
- [ ] 5.2 Add applied URL set to Redis cache so exclusion check is O(1) without repeated DB queries during a search session
- [ ] 5.3 Create `GET /jobs/applied` endpoint returning all applied jobs (title, company, url, fit_tier, applied_at) ordered by applied_at DESC
- [ ] 5.4 Test: apply to a job, run a new search, verify the applied job URL does not reappear in any tier

## 6. Cold Mail Contact Discovery

- [ ] 6.1 Create `backend/services/apollo.py` — query Apollo.io People Search API for a company name, filter by HR/recruiting title keywords, return list of contact dicts (name, title, email, linkedin_url)
- [ ] 6.2 Add Redis caching for Apollo results (key: `apollo:{company_name_lower}`, TTL: 24hr)
- [ ] 6.3 Create `backend/services/contact_filter.py` — exclude contacts whose email exists in `sent_mails` for the current user
- [ ] 6.4 Create `backend/api/coldmail.py` with `POST /coldmail/discover` endpoint — accepts `{company_name, job_result_id (optional)}`, runs Apollo + filter, saves to `hr_contacts` table, returns contact list
- [ ] 6.5 Test: discover contacts for a real company, verify at least 5 contacts returned with emails; verify a previously sent contact does not appear

## 7. Cold Email Draft Generation

- [ ] 7.1 Create `backend/services/email_drafter.py` — GPT-4o prompt with two branches: (a) job-linked: resume profile + job description + HR name/title → personalized draft; (b) direct: resume profile + HR name/title + company → open-application draft
- [ ] 7.2 Create `POST /coldmail/draft` endpoint — accepts `{hr_contact_id, job_result_id (optional)}`, generates draft, saves to `cold_mail_drafts` (overwriting if exists for same user+contact), returns `{subject, body}`
- [ ] 7.3 Test: generate a job-linked draft and verify it references the job title; generate a direct draft and verify it is general/open-application style

## 8. Sent Mail Tracking

- [ ] 8.1 Create `PATCH /coldmail/{hr_contact_id}/sent` endpoint — inserts row into `sent_mails` with `hr_contact_id`, `cold_mail_draft_id`, `sent_at`, `user_id`
- [ ] 8.2 Create `GET /coldmail/sent` endpoint returning all sent mail entries (contact name, title, company, email, draft subject, sent_at) ordered by sent_at DESC
- [ ] 8.3 Test: mark a contact as sent, run discovery for same company, verify that contact does not appear in new results

## 9. Streamlit Frontend

- [ ] 9.1 Scaffold multi-page Streamlit app: `pages/1_Profile.py`, `pages/2_Job_Search.py`, `pages/3_Cold_Mail.py`, `pages/4_History.py`
- [ ] 9.2 Create `frontend/api_client.py` — thin HTTP client (httpx) wrapping all backend endpoints
- [ ] 9.3 Build Profile page: file uploader, call `POST /resume/upload`, display extracted skills grid, job titles, years experience, summary
- [ ] 9.4 Build Job Search page: "Search Jobs" button (calls `POST /jobs/search` with loading spinner), render 3 tier sections (High/Medium/Low), each job as a card with title, company, location, score, reason, posting date, job link, "Applied ✓" button, "Find HR →" button
- [ ] 9.5 Wire "Applied ✓" button to call `PATCH /jobs/{id}/apply` and update card state immediately
- [ ] 9.6 Build Cold Mail page: company name input + "Find Contacts" button, contact cards with name/title/email/"Draft Email"/"Mark Sent ✓", draft display with editable subject + body + "Copy to Clipboard"
- [ ] 9.7 Wire "Find HR →" from job card to navigate to Cold Mail page with company name and job_result_id pre-populated in session state
- [ ] 9.8 Wire "Mark Sent ✓" button to call `PATCH /coldmail/{id}/sent` and disable the button immediately
- [ ] 9.9 Build History page: two sections — Applied Jobs (table: title, company, tier, applied_at, link) and Sent Mails (table: contact name, company, subject, sent_at); empty states for both
- [ ] 9.10 Add "Copy to Clipboard" functionality using `pyperclip` or Streamlit `st.code` block with copy button

## 10. Integration Testing & Polish

- [ ] 10.1 End-to-end test: upload resume → search jobs → apply to one → verify it doesn't reappear → find HR for another → draft email → mark sent → verify History shows both entries
- [ ] 10.2 Verify applied URL exclusion survives a container restart (data persists in Postgres volume)
- [ ] 10.3 Verify sent contact exclusion survives a container restart
- [ ] 10.4 Add `COMPOSE_PROFILES` or health checks so backend waits for Postgres and Redis to be ready before starting
- [ ] 10.5 Write `README.md` with: prerequisites (Docker, API keys), setup steps (copy `.env.example` → `.env`, add keys, `docker compose up`), and a description of each page
