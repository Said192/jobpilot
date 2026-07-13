"""Milestone 3: LangGraph agent endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from agents.graph import run_agent
from backend.routers.deps import get_current_user
from backend.schemas.core import AgentRequest
from database.models import User
from database.session import get_db

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/run")
def run(req: AgentRequest, db: Session = Depends(get_db),
        user: User = Depends(get_current_user)):
    try:
        return run_agent(db=db, user_id=user.id, task=req.task,
                         resume_id=req.resume_id, job_id=req.job_id, query=req.query)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
