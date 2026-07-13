"""Pydantic v2 schemas shared across routers."""
from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ParsedResume(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    summary: str = ""


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    parsed: dict
    uploaded_at: dt.datetime


class JobFilters(BaseModel):
    keywords: str = ""
    location: str = ""
    remote: bool | None = None
    experience_level: str = ""
    posted_within_days: int | None = None
    sources: list[str] = Field(default_factory=list)  # empty = all enabled
    limit_per_source: int = Field(default=30, ge=1, le=100)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    location: str
    remote: bool
    experience_level: str
    salary_text: str
    source: str
    job_url: str | None
    posted_at: dt.datetime | None
    company_name: str = ""
    description: str = ""


class MatchResult(BaseModel):
    job: JobOut
    score: float = Field(ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)


class MatchResponse(BaseModel):
    resume_id: int
    backend: str
    results: list[MatchResult]


class IngestResponse(BaseModel):
    fetched: int
    inserted: int
    duplicates: int
    per_source: dict[str, int]
    errors: dict[str, str] = Field(default_factory=dict)


class GenerateRequest(BaseModel):
    resume_id: int
    job_id: int
    kind: Literal["resume", "cover_letter"] = "cover_letter"
    tone: str = "professional"


class AnalyzeResponse(BaseModel):
    strengths: list[str]
    weaknesses: list[str]
    missing_keywords: list[str]
    ats_score: int = Field(ge=0, le=100)
    notes: str = ""
    llm_used: bool = False


class ApplicationIn(BaseModel):
    job_id: int
    resume_id: int | None = None
    status: str = "wishlist"
    notes: str = ""


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    resume_id: int | None
    status: str
    notes: str
    created_at: dt.datetime
    job_title: str = ""
    company_name: str = ""


class AgentRequest(BaseModel):
    task: str
    resume_id: int | None = None
    job_id: int | None = None
    query: str = ""


class RagAskRequest(BaseModel):
    question: str
    top_k: int = Field(default=4, ge=1, le=10)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    is_admin: bool
