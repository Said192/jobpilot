"""Shared fixtures: isolated in-memory-ish SQLite DB per test session + API client."""
from __future__ import annotations

import os
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_jobpilot.db")


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from backend.main import app
    from database.session import Base, engine
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db():
    from database.session import Base, SessionLocal, engine
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


SAMPLE_RESUME = """Jane Doe
jane.doe@example.com | +1 555 010 2030

Summary
Backend developer with a focus on Python APIs and data tooling.

Skills
Python, FastAPI, SQL, Docker, Git, Pandas, PostgreSQL

Experience
Backend Intern at Acme Corp — built REST APIs with FastAPI and PostgreSQL
Data assistant — cleaned datasets with Pandas

Projects
JobPilot clone — FastAPI + Streamlit job search tool

Education
BSc Computer Science, Example University
"""
