"""
Resume upload and profile endpoints.

POST /resume/upload  — upload PDF/DOCX, extract text, run GPT-4o, save profile
GET  /resume/profile — return latest profile for default user
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import Resume
from app.services.resume_parser import extract_text
from app.services.profile_extractor import extract_profile

router = APIRouter()
settings = get_settings()

ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
}
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}

DEFAULT_USER_ID = 1


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    Accept a PDF or DOCX resume, extract text, run GPT-4o profile extraction,
    save to DB, and return the structured profile.
    """
    # ── Validation ────────────────────────────────────────────────────────
    filename = file.filename or "resume"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a PDF or DOCX file.",
        )

    file_bytes = await file.read()

    if len(file_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=400,
            detail="File too large. Maximum size is 5MB.",
        )

    # ── Text extraction ───────────────────────────────────────────────────
    try:
        raw_text = extract_text(filename, file_bytes)
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=f"Could not extract text from file: {str(e)}",
        )

    if not raw_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No text found in the uploaded file. Is it a scanned image?",
        )

    # ── GPT-4o profile extraction ─────────────────────────────────────────
    try:
        parsed_profile = await extract_profile(raw_text)
    except RuntimeError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Profile extraction failed. Please try again. ({str(e)})",
        )

    # ── Persist to DB ─────────────────────────────────────────────────────
    resume = Resume(
        user_id=DEFAULT_USER_ID,
        filename=filename,
        raw_text=raw_text,
        parsed_profile=parsed_profile,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return {
        "id": resume.id,
        "filename": resume.filename,
        "uploaded_at": resume.uploaded_at.isoformat(),
        "profile": parsed_profile,
    }


@router.get("/profile")
def get_profile(db: Session = Depends(get_db)):
    """
    Return the most recently uploaded resume profile for the default user.
    Returns 404 if no resume has been uploaded yet.
    """
    resume = (
        db.query(Resume)
        .filter(Resume.user_id == DEFAULT_USER_ID)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="No resume found. Please upload a resume first.",
        )

    return {
        "id": resume.id,
        "filename": resume.filename,
        "uploaded_at": resume.uploaded_at.isoformat(),
        "profile": resume.parsed_profile,
    }
