"""Score jobs against a resume."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.routers.deps import get_current_user
from backend.routers.jobs import job_to_out
from backend.schemas.core import MatchResponse, MatchResult
from backend.services.matcher import score_jobs, skill_gap
from database.models import Job, Resume, User
from database.session import get_db

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("/{resume_id}", response_model=MatchResponse)
def match(resume_id: int, top_k: int = Query(20, ge=1, le=100),
          min_score: float = Query(0, ge=0, le=100),
          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    jobs = db.scalars(select(Job).options(joinedload(Job.company))
                      .order_by(Job.ingested_at.desc()).limit(500)).unique().all()
    if not jobs:
        return MatchResponse(resume_id=resume_id, backend="n/a", results=[])

    job_texts = [f"{j.title}\n{j.description}" for j in jobs]
    backend, scores = score_jobs(resume.raw_text, job_texts)
    resume_skills = resume.parsed.get("skills", [])

    results: list[MatchResult] = []
    for job, score in zip(jobs, scores):
        if score < min_score:
            continue
        matched, missing = skill_gap(resume_skills, f"{job.title}\n{job.description}")
        results.append(MatchResult(job=job_to_out(job), score=score,
                                   matched_skills=matched, missing_skills=missing[:15]))
    results.sort(key=lambda r: r.score, reverse=True)
    return MatchResponse(resume_id=resume_id, backend=backend, results=results[:top_k])
