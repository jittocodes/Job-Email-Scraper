"""
Filter HR contacts: exclude any whose email has been marked as sent.
"""
from sqlalchemy.orm import Session
from app.models.models import SentMail, HRContact


def get_sent_emails(db: Session, user_id: int) -> set[str]:
    """Return the set of emails the user has already sent a cold mail to."""
    rows = (
        db.query(HRContact.email)
        .join(SentMail, SentMail.hr_contact_id == HRContact.id)
        .filter(SentMail.user_id == user_id)
        .all()
    )
    return {r.email for r in rows}


def filter_contacts(
    contacts: list[dict],
    sent_emails: set[str],
) -> list[dict]:
    """Remove contacts whose email is in the sent_emails set."""
    return [c for c in contacts if c.get("email", "").lower() not in {e.lower() for e in sent_emails}]
