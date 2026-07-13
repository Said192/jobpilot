"""De-duplication + ingestion of RawJobs into the database.

Rule: a job is unique by job_url, or by sha256(company|title|location)
when no URL exists. Enforced both here and by DB unique constraints.
"""
from __future__ import annotations

import hashlib
import logging
import re

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.services.job_sources.base import RawJob
from database.models import Company, Job

logger = logging.getLogger(__name__)

_WS = re.compile(r"\s+")


def _norm(value: str) -> str:
    return _WS.sub(" ", value.strip().lower())


def dedupe_hash(company: str, title: str, location: str) -> str:
    payload = f"{_norm(company)}|{_norm(title)}|{_norm(location)}"
    return hashlib.sha256(payload.encode()).hexdigest()


def get_or_create_company(db: Session, name: str) -> Company:
    name = name.strip() or "Unknown"
    company = db.scalar(select(Company).where(Company.name == name))
    if company is None:
        company = Company(name=name)
        db.add(company)
        db.flush()
    return company


def ingest_jobs(db: Session, raw_jobs: list[RawJob]) -> tuple[int, int]:
    """Insert RawJobs, skipping duplicates. Returns (inserted, duplicates)."""
    inserted = duplicates = 0
    for raw in raw_jobs:
        if not raw.title:
            continue
        h = dedupe_hash(raw.company, raw.title, raw.location)
        exists = db.scalar(
            select(Job.id).where(
                (Job.dedupe_hash == h)
                | ((Job.job_url.is_not(None)) & (Job.job_url == raw.job_url))
            ).limit(1)
        ) if raw.job_url else db.scalar(select(Job.id).where(Job.dedupe_hash == h).limit(1))
        if exists:
            duplicates += 1
            continue
        company = get_or_create_company(db, raw.company)
        job = Job(
            company_id=company.id, title=raw.title[:512],
            description=raw.description, location=raw.location[:255],
            remote=raw.remote, experience_level=raw.experience_level[:64],
            salary_text=raw.salary_text[:255], source=raw.source,
            job_url=raw.job_url, dedupe_hash=h, posted_at=raw.posted_at,
        )
        db.add(job)
        try:
            db.flush()
            inserted += 1
        except IntegrityError:  # racing duplicate — constraint wins
            db.rollback()
            duplicates += 1
    db.commit()
    return inserted, duplicates
