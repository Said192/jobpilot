"""Resume upload + retrieval."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.routers.deps import get_current_user
from backend.schemas.core import AnalyzeResponse, ResumeOut
from backend.services.generator import analyze_resume
from backend.services.resume_parser import parse_resume
from database.models import Resume, User
from database.session import get_db

router = APIRouter(prefix="/resumes", tags=["resumes"])

ALLOWED = (".pdf", ".docx", ".txt")
MAX_BYTES = 5 * 1024 * 1024


@router.post("", response_model=ResumeOut, status_code=201)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db),
                        user: User = Depends(get_current_user)):
    if not file.filename or not file.filename.lower().endswith(ALLOWED):
        raise HTTPException(400, f"Unsupported file type. Allowed: {ALLOWED}")
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too large (max 5 MB)")
    try:
        raw_text, parsed = parse_resume(file.filename, data)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc)) from exc
    if not raw_text.strip():
        raise HTTPException(422, "Could not extract any text from the file")
    resume = Resume(user_id=user.id, filename=file.filename,
                    raw_text=raw_text, parsed=parsed.model_dump())
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=list[ResumeOut])
def list_resumes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(select(Resume).where(Resume.user_id == user.id)
                      .order_by(Resume.uploaded_at.desc())).all()


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    return resume


@router.get("/{resume_id}/analyze", response_model=AnalyzeResponse)
def analyze(resume_id: int, job_id: int | None = None,
            db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    job_desc = ""
    if job_id:
        from database.models import Job
        job = db.get(Job, job_id)
        if job is None:
            raise HTTPException(404, "Job not found")
        job_desc = f"{job.title}\n{job.description}"
    return analyze_resume(resume.parsed, resume.raw_text, job_desc)
