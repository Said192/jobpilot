"""Milestone 2: tailored resume + cover letter generation and export."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.routers.deps import get_current_user
from backend.schemas.core import GenerateRequest
from backend.services.exporter import to_docx, to_pdf
from backend.services.generator import (generate_cover_letter,
                                        generate_tailored_resume)
from database.models import Application, CoverLetter, Job, Resume, User
from database.session import get_db

router = APIRouter(prefix="/generate", tags=["generate"])


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "document"


@router.post("")
def generate(req: GenerateRequest, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    resume = db.get(Resume, req.resume_id)
    job = db.get(Job, req.job_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    if job is None:
        raise HTTPException(404, "Job not found")

    company = job.company.name if job.company else "the company"
    if req.kind == "cover_letter":
        text, llm_used = generate_cover_letter(resume.parsed, job.title, company,
                                               job.description, req.tone)
        title = f"Cover Letter — {job.title} @ {company}"
    else:
        text, llm_used = generate_tailored_resume(resume.parsed, job.title, company,
                                                  job.description)
        title = f"Tailored Resume — {job.title} @ {company}"

    base = f"{req.kind}-{_slug(company)}-{_slug(job.title)}-{job.id}"
    docx_path = pdf_path = ""
    export_errors = []
    for fmt, fn in (("docx", to_docx), ("pdf", to_pdf)):
        try:
            path = fn(title, text, f"{base}.{fmt}")
            if fmt == "docx":
                docx_path = path
            else:
                pdf_path = path
        except RuntimeError as exc:
            export_errors.append(str(exc))

    if req.kind == "cover_letter":
        app = (db.query(Application).filter_by(user_id=user.id, job_id=job.id).first()
               or Application(user_id=user.id, job_id=job.id, resume_id=resume.id))
        db.add(app)
        db.flush()
        db.add(CoverLetter(application_id=app.id, content=text,
                           file_path_docx=docx_path, file_path_pdf=pdf_path))
        db.commit()

    return {"title": title, "text": text, "llm_used": llm_used,
            "docx_path": docx_path, "pdf_path": pdf_path,
            "export_errors": export_errors,
            "note": None if llm_used else
            "No LLM key configured — deterministic template used. Set OPENAI_API_KEY or GEMINI_API_KEY for AI generation."}


@router.get("/download")
def download(path: str):
    if not path.startswith("data/exports/") or ".." in path:
        raise HTTPException(400, "Invalid path")
    return FileResponse(path)
