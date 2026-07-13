"""Application tracker (wishlist / applied / interview / offer / rejected)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.routers.deps import get_current_user
from backend.schemas.core import ApplicationIn, ApplicationOut
from database.models import Application, ApplicationStatus, Job, User
from database.session import get_db

router = APIRouter(prefix="/applications", tags=["applications"])


def _out(app: Application) -> ApplicationOut:
    return ApplicationOut(
        id=app.id, job_id=app.job_id, resume_id=app.resume_id,
        status=app.status.value, notes=app.notes, created_at=app.created_at,
        job_title=app.job.title if app.job else "",
        company_name=app.job.company.name if app.job and app.job.company else "",
    )


@router.post("", response_model=ApplicationOut, status_code=201)
def create(payload: ApplicationIn, db: Session = Depends(get_db),
           user: User = Depends(get_current_user)):
    if db.get(Job, payload.job_id) is None:
        raise HTTPException(404, "Job not found")
    try:
        status = ApplicationStatus(payload.status)
    except ValueError:
        raise HTTPException(400, f"Invalid status. One of: {[s.value for s in ApplicationStatus]}")
    app = Application(user_id=user.id, job_id=payload.job_id,
                      resume_id=payload.resume_id, status=status, notes=payload.notes)
    db.add(app)
    db.commit()
    db.refresh(app)
    return _out(app)


@router.get("", response_model=list[ApplicationOut])
def list_apps(status: str = "", db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    stmt = (select(Application).options(joinedload(Application.job).joinedload(Job.company))
            .where(Application.user_id == user.id).order_by(Application.updated_at.desc()))
    if status:
        stmt = stmt.where(Application.status == ApplicationStatus(status))
    return [_out(a) for a in db.scalars(stmt).unique().all()]


@router.patch("/{app_id}", response_model=ApplicationOut)
def update(app_id: int, payload: ApplicationIn, db: Session = Depends(get_db),
           user: User = Depends(get_current_user)):
    app = db.get(Application, app_id)
    if app is None or app.user_id != user.id:
        raise HTTPException(404, "Application not found")
    app.status = ApplicationStatus(payload.status)
    app.notes = payload.notes
    db.commit()
    db.refresh(app)
    return _out(app)


@router.get("/metrics/summary")
def metrics(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from database.models import Company, Resume
    by_status = dict(db.execute(
        select(Application.status, func.count()).where(Application.user_id == user.id)
        .group_by(Application.status)).all())
    top_companies = db.execute(
        select(Company.name, func.count(Job.id)).join(Job).group_by(Company.name)
        .order_by(func.count(Job.id).desc()).limit(5)).all()
    return {
        "jobs_total": db.scalar(select(func.count(Job.id))) or 0,
        "resumes": db.scalar(select(func.count(Resume.id)).where(Resume.user_id == user.id)) or 0,
        "applications": {s.value: by_status.get(s, 0) for s in ApplicationStatus},
        "top_companies": [{"name": n, "jobs": c} for n, c in top_companies],
    }
