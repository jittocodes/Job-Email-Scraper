## Context

Greenfield personal tool for a Data/AI Engineer to streamline job hunting. No existing codebase to integrate with. The tool must work reliably as a single-developer daily driver before any product considerations. The primary constraints are: (1) only real job links posted in the last 48 hours, (2) permanent deduplication of applied jobs and contacted HR people, (3) the entire stack must run with a single `docker compose up`.

Key external dependencies and their limitations:
- **JSearch (RapidAPI)**: 500 free requests/month. A single full search (30 jobs) uses ~1-3 requests depending on pagination.
- **Apollo.io**: 10,000 free credits/month. Each people search costs ~1-5 credits.
- **OpenAI**: Pay-per-use. ~$0.10 per full search session (parse + score + draft).
- **Remotive**: Fully free, unlimited, remote-only jobs.

## Goals / Non-Goals

**Goals:**
- Single `docker compose up` starts the entire stack
- Resume upload → structured profile extraction in < 15 seconds
- Job search returns exactly 30 ranked jobs (10 High / 10 Medium / 10 Low) from last 48 hours
- Applied jobs never resurface across sessions (URL-level dedup, persisted in Postgres)
- Cold mail contacts never resurface once marked sent (person-level dedup, persisted in Postgres)
- Cold email drafts generated and editable before copying
- All data stays local (no third-party storage of resume or emails)

**Non-Goals:**
- Sending emails from within the app (copy-paste to Gmail/Outlook)
- Multi-user authentication or user accounts
- Cloud deployment (local Docker only for now)
- LinkedIn scraping (ToS risk)
- Resume editing / builder
- Interview scheduling
- Automated job applications

## Decisions

### Decision 1: FastAPI backend + Streamlit frontend (not monolithic Streamlit)

**Chosen**: FastAPI REST API backend + Streamlit frontend that calls HTTP endpoints.

**Why over monolithic Streamlit**: All business logic lives in FastAPI and survives a future frontend migration to React when this becomes a product. Streamlit sessions are stateless; Streamlit just calls the API and renders results. The FastAPI backend is also independently testable via Swagger UI at `/docs`.

**Why over Flask**: FastAPI gives automatic OpenAPI docs, async support, and Pydantic validation with minimal boilerplate — critical when integrating 3+ external APIs.

---

### Decision 2: JSearch (primary) + Remotive (secondary) for job data

**Chosen**: JSearch via RapidAPI as the primary source, supplemented by Remotive for remote roles.

**Why JSearch over direct scraping**: JSearch aggregates LinkedIn + Indeed data legally via their API. Direct scraping of LinkedIn is a ToS violation. JSearch supports `date_posted=today/3days` filtering and returns actual job URLs.

**Why add Remotive**: Zero cost, no rate limits, strong DE/AI remote role coverage. Fills quota gaps and costs nothing.

**Why not Adzuna as primary**: JSearch has better coverage for US tech roles (LinkedIn + Indeed data). Adzuna is a fallback option if JSearch quota runs out.

---

### Decision 3: Fit scoring via GPT-4o-mini, score-then-bucket approach

**Chosen**: Send resume JSON + job description to GPT-4o-mini, get a score 0–100 + one-line reason. Fetch top 30 scored jobs. Sort descending. Positions 1–10 → High, 11–20 → Medium, 21–30 → Low.

**Why score-then-bucket over direct H/M/L classification**: Direct classification produces uneven buckets (e.g., 25 High, 5 Low). Score-then-bucket always yields exactly 10/10/10 with the best available in each tier.

**Why GPT-4o-mini over GPT-4o for scoring**: Scoring 30 jobs requires 30 LLM calls. GPT-4o-mini is 10x cheaper with sufficient accuracy for binary signal (relevant vs. not). GPT-4o is reserved for resume parsing and email drafting where quality matters.

**Strategy for staying in JSearch quota**: Fetch 50 candidates from JSearch, score all 50, take top 30 after scoring. This ensures enough depth to fill all three tiers with quality matches.

---

### Decision 4: Redis for caching, not just for Celery

**Chosen**: Redis caches job search results (TTL: 2 hours) and Apollo contact results (TTL: 24 hours).

**Why**: A job search takes 10–30 seconds (API calls + 30 LLM scoring calls). Re-renders and page navigations in Streamlit would be intolerable without caching. Redis also serves as a fast lookup for "has this URL been applied to?" before returning results, reducing DB hits.

**TTL rationale**: 2 hours for jobs (they change frequently, but re-scraping within a session is wasteful). 24 hours for HR contacts (people change jobs rarely within a day).

---

### Decision 5: Deduplication strategy

**Jobs**: Deduplicate by `job_url` per user. Same job reposted at a different URL will reappear — this is acceptable because it's a genuinely different listing. `is_applied = true` is permanent (no undo in v1, by design — prevents accidental re-application).

**HR Contacts**: Deduplicate by `(email, user_id)`. Marking a mail sent on person A at Company X does not suppress other contacts at Company X. A person can only be contacted once.

---

### Decision 6: PostgreSQL over SQLite for future-proofing

**Chosen**: PostgreSQL 15 in a Docker container with a persistent named volume.

**Why over SQLite**: The requirement states SQL should be deployed as a Docker image. PostgreSQL handles concurrent writes correctly when the app scales to multiple users. SQLite's WAL mode would work for single-user, but migrating later is disruptive. The Docker Compose overhead is trivial.

**Migration**: Alembic handles schema migrations. `alembic upgrade head` runs automatically on backend container startup.

---

### Decision 7: `user_id` in all tables (single-user now, multi-user ready)

**Chosen**: Every table includes a `user_id` FK. For v1, a single default user (`id=1`) is seeded on first startup. No auth UI.

**Why**: Adding `user_id` later requires a full migration. Adding it now costs two lines per table and zero UX complexity.

---

### Decision 8: uv for Python environment management

**Chosen**: `uv` for virtual environment and dependency management, with `uv.lock` committed.

**Why**: Faster than pip, deterministic lockfile, Docker-native (`uv pip sync uv.lock` in Dockerfile). The user specified this in requirements.

## Risks / Trade-offs

**JSearch quota exhaustion (500 req/mo free)**
→ Mitigation: Cache search results in Redis (TTL 2hr). Display last-search timestamp so user doesn't re-search needlessly. Add quota warning in UI when approaching limit. Document Adzuna as a drop-in fallback.

**Apollo.io credit exhaustion (10,000 credits/mo free)**
→ Mitigation: Cache Apollo results in Redis (TTL 24hr) and in `hr_contacts` table. Never re-query Apollo for a company already in the DB within 24 hours.

**GPT-4o-mini fit scoring accuracy**
→ Mitigation: Score is shown alongside fit tier. User can see the 0-100 score and one-line reason. If a Low Fit job looks interesting, user can still act on it. The score is guidance, not a gate.

**Streamlit session state complexity**
→ Mitigation: Streamlit is a thin rendering layer only. All state lives in the FastAPI backend (Postgres + Redis). Streamlit pages call API endpoints and render JSON — they hold no application state themselves.

**Cold email quality for direct (non-job-linked) outreach**
→ Mitigation: When no job description is available, the prompt instructs GPT-4o to write a general "open application" style email based on the resume profile. Quality will be lower than job-linked drafts — UI will note this.

**Docker Compose networking on Windows**
→ Mitigation: Use named Docker network `app-network`. Services reference each other by container name (e.g., `postgres`, `redis`). Document WSL2 backend requirement for Windows users.

## Migration Plan

1. `docker compose up --build` — builds all images, starts Postgres + Redis + backend + frontend
2. Backend runs `alembic upgrade head` on startup — creates all tables, seeds default user
3. No data migration needed (greenfield)
4. `.env.example` provided — user copies to `.env` and adds API keys before first run

**Rollback**: `docker compose down -v` destroys all containers and volumes. Clean slate.

## Open Questions

- **Job search depth**: Fetching 50 candidates to score and keep 30 — is 50 enough to reliably fill all three tiers for niche DE/AI roles in certain markets? May need to bump to 75 if Low Fit tier is frequently under-populated.
- **Apollo rate limiting**: Apollo's free tier has per-minute rate limits in addition to monthly credits. Need to test actual rate limit behavior and add retry-with-backoff.
- **Streamlit → React migration trigger**: When exactly does the frontend migrate? Likely when a second user wants access. No action needed now.
