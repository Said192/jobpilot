"""Agent nodes. Each node: one job, typed AgentState in/out, graceful failure.

Nodes reuse the same battle-tested services as the REST API — the graph adds
orchestration, not duplicate logic.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from agents.state import AgentState
from backend.services import llm
from backend.services.generator import (analyze_resume, generate_cover_letter,
                                        generate_tailored_resume)
from backend.services.job_sources.registry import get_sources
from backend.services.matcher import score_jobs, skill_gap

logger = logging.getLogger(__name__)


def load_context(db: Session, state: AgentState) -> AgentState:
    """Load resume + job rows referenced by ids into the state."""
    from database.models import Job, Resume
    try:
        if state.resume_id:
            resume = db.get(Resume, state.resume_id)
            if resume and resume.user_id == state.user_id:
                state.resume_parsed = resume.parsed
                state.resume_text = resume.raw_text
        if state.job_id:
            job = db.get(Job, state.job_id)
            if job:
                state.job = {"id": job.id, "title": job.title,
                             "company": job.company.name if job.company else "",
                             "description": job.description}
        state.note("load_context")
    except Exception as exc:  # noqa: BLE001
        state.fail("load_context", exc)
    return state


def search_node(db: Session, state: AgentState) -> AgentState:
    try:
        results = []
        for source in get_sources():
            for raw in source.fetch(keywords=state.query, limit=10):
                results.append({"title": raw.title, "company": raw.company,
                                "url": raw.job_url, "source": raw.source})
        state.search_results = results[:30]
        state.note(f"search ({len(results)} found)")
    except Exception as exc:  # noqa: BLE001
        state.fail("search", exc)
    return state


def resume_analyzer_node(db: Session, state: AgentState) -> AgentState:
    try:
        if not state.resume_text:
            raise ValueError("resume_id required")
        job_desc = state.job.get("description", "")
        state.analysis = analyze_resume(state.resume_parsed, state.resume_text,
                                        job_desc).model_dump()
        state.note("resume_analyzer")
    except Exception as exc:  # noqa: BLE001
        state.fail("resume_analyzer", exc)
    return state


def matcher_node(db: Session, state: AgentState) -> AgentState:
    try:
        if not (state.resume_text and state.job):
            raise ValueError("resume_id and job_id required")
        job_text = state.job["title"] + "\n" + state.job["description"]
        backend, scores = score_jobs(state.resume_text, [job_text])
        matched, missing = skill_gap(state.resume_parsed.get("skills", []), job_text)
        state.match = {"score": scores[0] if scores else 0, "backend": backend,
                       "matched_skills": matched, "missing_skills": missing}
        state.note("matcher")
    except Exception as exc:  # noqa: BLE001
        state.fail("matcher", exc)
    return state


def resume_writer_node(db: Session, state: AgentState) -> AgentState:
    try:
        if not (state.resume_parsed and state.job):
            raise ValueError("resume_id and job_id required")
        text, _ = generate_tailored_resume(state.resume_parsed, state.job["title"],
                                           state.job["company"], state.job["description"])
        state.generated_resume = text
        state.note("resume_writer")
    except Exception as exc:  # noqa: BLE001
        state.fail("resume_writer", exc)
    return state


def cover_letter_node(db: Session, state: AgentState) -> AgentState:
    try:
        if not (state.resume_parsed and state.job):
            raise ValueError("resume_id and job_id required")
        text, _ = generate_cover_letter(state.resume_parsed, state.job["title"],
                                        state.job["company"], state.job["description"])
        state.cover_letter = text
        state.note("cover_letter")
    except Exception as exc:  # noqa: BLE001
        state.fail("cover_letter", exc)
    return state


def company_research_node(db: Session, state: AgentState) -> AgentState:
    try:
        company = state.job.get("company") or state.query
        if not company:
            raise ValueError("job_id or query required")
        from sqlalchemy import func, select
        from database.models import Company, Job
        row = db.execute(select(Company).where(func.lower(Company.name) == company.lower())).scalar()
        known_jobs = []
        if row:
            known_jobs = [{"id": j.id, "title": j.title} for j in row.jobs[:10]]
        blurb = llm.complete(
            f"Give a brief, factual 4-bullet overview a candidate should know before "
            f"interviewing at {company}. If you are unsure, say so.",
            system="You are a careful research assistant. Never invent specifics.") or \
            "(No LLM key configured — showing only locally stored data.)"
        state.company_research = {"company": company, "known_openings": known_jobs,
                                  "overview": blurb}
        state.note("company_research")
    except Exception as exc:  # noqa: BLE001
        state.fail("company_research", exc)
    return state


def interview_coach_node(db: Session, state: AgentState) -> AgentState:
    try:
        topic = state.job.get("title") or state.query or "software engineering"
        text = llm.complete(
            f"Generate 6 realistic interview questions with model answers for a "
            f"{topic} role. Candidate skills: {state.resume_parsed.get('skills', [])}",
            system="You are an interview coach.", max_tokens=1500)
        state.coaching = text or (
            f"(No LLM key configured.) Practice fundamentals for {topic}: walk through a "
            "recent project end-to-end, prepare a strengths/weaknesses answer, and review "
            "the skills listed in the job description — especially any in your gap list.")
        state.note("interview_coach")
    except Exception as exc:  # noqa: BLE001
        state.fail("interview_coach", exc)
    return state


def career_advisor_node(db: Session, state: AgentState) -> AgentState:
    try:
        skills = state.resume_parsed.get("skills", [])
        text = llm.complete(
            f"Given these skills: {skills}, and this question: '{state.query}', give "
            "focused career advice in under 200 words.",
            system="You are a pragmatic career advisor.")
        state.advice = text or (
            "(No LLM key configured.) Rule of thumb: pick roles where you already match "
            "60%+ of the required skills, and close the top 2 gaps with small public "
            "projects — your gap list from the matcher is the roadmap.")
        state.note("career_advisor")
    except Exception as exc:  # noqa: BLE001
        state.fail("career_advisor", exc)
    return state
