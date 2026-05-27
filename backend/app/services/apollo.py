"""
Apollo.io People Search API integration.
Finds HR / recruiting contacts at a given company.
"""
import json
import httpx
from app.core.config import get_settings

settings = get_settings()

APOLLO_PEOPLE_SEARCH = "https://api.apollo.io/v1/mixed_people/search"

# Job titles to search for at the target company
HR_TITLE_KEYWORDS = [
    "HR",
    "Human Resources",
    "Recruiter",
    "Technical Recruiter",
    "Talent Acquisition",
    "Talent Partner",
    "People Operations",
    "Engineering Manager",
    "Head of Engineering",
    "VP Engineering",
    "CTO",
]


def _map_contact(person: dict) -> dict | None:
    """Map an Apollo person dict to our internal contact format."""
    email = person.get("email")
    if not email or "@" not in email:
        return None  # skip contacts without a valid email
    return {
        "contact_name": f"{person.get('first_name', '')} {person.get('last_name', '')}".strip(),
        "contact_title": person.get("title", ""),
        "email": email,
        "linkedin_url": person.get("linkedin_url") or None,
        "company_name": person.get("organization", {}).get("name", "") if person.get("organization") else "",
    }


async def search_contacts(company_name: str, max_results: int = 15) -> list[dict]:
    """
    Query Apollo.io for HR/recruiting contacts at the specified company.
    Returns a list of normalized contact dicts.
    Raises RuntimeError on API failure.
    """
    if not settings.apollo_api_key:
        raise RuntimeError("APOLLO_API_KEY is not configured")

    payload = {
        "api_key": settings.apollo_api_key,
        "q_organization_name": company_name,
        "person_titles": HR_TITLE_KEYWORDS,
        "page": 1,
        "per_page": max_results,
        "contact_email_status": ["verified", "guessed", "unavailable", "bounced", "pending_manual_fulfillment"],
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(APOLLO_PEOPLE_SEARCH, json=payload)
        resp.raise_for_status()
        data = resp.json()

    contacts = []
    for person in data.get("people", []):
        mapped = _map_contact(person)
        if mapped:
            contacts.append(mapped)

    return contacts
