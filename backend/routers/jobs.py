"""Job ingestion (from legal sources) + listing with filters."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.routers.deps import get_current_user
from backend.schemas.core import IngestResponse, JobFilters, JobOut
from backend.services.dedupe import ingest_jobs
from backend.services.job_sources.registry import all_source_names, get_sources
from database.models import Job, SearchHistory, User
from database.session import get_db

router = APIRouter(prefix="/jobs", tags=["jobs"])


def job_to_out(job: Job, include_description: bool = False) -> JobOut:
    return JobOut(
        id=job.id, title=job.title, location=job.location, remote=job.remote,
        experience_level=job.experience_level, salary_text=job.salary_text,
        source=job.source, job_url=job.job_url, posted_at=job.posted_at,
        company_name=job.company.name if job.company else "",
        description=(job.description if include_description else "")[:8000],
    )


@router.get("/sources")
def sources():
    enabled = [s.name for s in get_sources()]
    return {"all": all_source_names(), "enabled": enabled}


@router.post("/ingest", response_model=IngestResponse)
def ingest(filters: JobFilters, db: Session = Depends(get_db),
           user: User = Depends(get_current_user)):
    """Fetch from the chosen (or all enabled) legal sources and store, deduped."""
    fetched = inserted = duplicates = 0
    per_source: dict[str, int] = {}
    errors: dict[str, str] = {}
    for source in get_sources(filters.sources or None):
        try:
            raw = source.fetch(keywords=filters.keywords, limit=filters.limit_per_source)
        except Exception as exc:  # noqa: BLE001 — belt & suspenders; fetch() already guards
            errors[source.name] = str(exc)
            continue
        per_source[source.name] = len(raw)
        fetched += len(raw)
        ins, dup = ingest_jobs(db, raw)
        inserted += ins
        duplicates += dup
    db.add(SearchHistory(user_id=user.id, query=filters.model_dump(), results_count=inserted))
    db.commit()
    return IngestResponse(fetched=fetched, inserted=inserted,
                          duplicates=duplicates, per_source=per_source, errors=errors)


@router.get("", response_model=list[JobOut])
def list_jobs(keywords: str = "", location: str = "", remote: bool | None = None,
              experience_level: str = "", posted_within_days: int | None = Query(None, ge=1),
              source: str = "", limit: int = Query(50, ge=1, le=200), offset: int = 0,
              db: Session = Depends(get_db)):
    stmt = select(Job).options(joinedload(Job.company))
    if keywords:
        like = f"%{keywords}%"
        stmt = stmt.where(Job.title.ilike(like) | Job.description.ilike(like))
    if location:
        stmt = stmt.where(Job.location.ilike(f"%{location}%"))
    if remote is not None:
        stmt = stmt.where(Job.remote == remote)
    if experience_level:
        stmt = stmt.where(Job.experience_level.ilike(f"%{experience_level}%"))
    if source:
        stmt = stmt.where(Job.source == source)
    if posted_within_days:
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=posted_within_days)
        stmt = stmt.where(Job.posted_at.is_not(None), Job.posted_at >= cutoff)
    stmt = stmt.order_by(Job.ingested_at.desc()).limit(limit).offset(offset)
    return [job_to_out(j) for j in db.scalars(stmt).unique().all()]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if job is None:
        from fastapi import HTTPException
        raise HTTPException(404, "Job not found")
    return job_to_out(job, include_description=True)
