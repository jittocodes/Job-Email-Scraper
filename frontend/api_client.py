"""
Thin HTTP client wrapping all backend API endpoints.
Uses BACKEND_URL env var (defaults to http://localhost:8000).
"""
import os
import httpx

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
TIMEOUT = 120.0  # job search can take 30s+


def _url(path: str) -> str:
    return f"{BACKEND_URL}{path}"


# ─── Resume ───────────────────────────────────────────────────────────────────

def upload_resume(file_bytes: bytes, filename: str) -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        resp = client.post(
            _url("/resume/upload"),
            files={"file": (filename, file_bytes, _mime(filename))},
        )
        resp.raise_for_status()
        return resp.json()


def get_profile() -> dict | None:
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(_url("/resume/profile"))
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


def _mime(filename: str) -> str:
    if filename.lower().endswith(".pdf"):
        return "application/pdf"
    return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


# ─── Jobs ─────────────────────────────────────────────────────────────────────

def search_jobs() -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        resp = client.post(_url("/jobs/search"))
        resp.raise_for_status()
        return resp.json()


def get_job_results() -> dict:
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(_url("/jobs/results"))
        resp.raise_for_status()
        return resp.json()


def mark_applied(job_result_id: int) -> dict:
    with httpx.Client(timeout=10.0) as client:
        resp = client.patch(_url(f"/jobs/{job_result_id}/apply"))
        resp.raise_for_status()
        return resp.json()


def get_applied_jobs() -> list:
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(_url("/jobs/applied"))
        resp.raise_for_status()
        return resp.json()


# ─── Cold Mail ────────────────────────────────────────────────────────────────

def discover_contacts(company_name: str, job_result_id: int | None = None) -> dict:
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            _url("/coldmail/discover"),
            json={"company_name": company_name, "job_result_id": job_result_id},
        )
        resp.raise_for_status()
        return resp.json()


def generate_draft(hr_contact_id: int, job_result_id: int | None = None) -> dict:
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            _url("/coldmail/draft"),
            json={"hr_contact_id": hr_contact_id, "job_result_id": job_result_id},
        )
        resp.raise_for_status()
        return resp.json()


def mark_sent(hr_contact_id: int, cold_mail_draft_id: int | None = None) -> dict:
    with httpx.Client(timeout=10.0) as client:
        resp = client.patch(
            _url(f"/coldmail/{hr_contact_id}/sent"),
            json={"cold_mail_draft_id": cold_mail_draft_id},
        )
        resp.raise_for_status()
        return resp.json()


def get_sent_mails() -> list:
    with httpx.Client(timeout=10.0) as client:
        resp = client.get(_url("/coldmail/sent"))
        resp.raise_for_status()
        return resp.json()
