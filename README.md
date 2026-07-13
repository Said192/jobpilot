<p align="center"><img src="assets/logo.svg" alt="JobPilot" width="340"/></p>

<p align="center"><b>AI Job Search Agent</b> — resume parsing, legal job sources, semantic matching, tailored documents, LangGraph agents, RAG, and application tracking.<br/>
Python 3.12 · FastAPI · Streamlit · SQLAlchemy · LangGraph</p>

---

## Overview

JobPilot ingests your resume, pulls fresh listings from **legal, API-friendly job sources**, de-duplicates them, scores every job against your resume (compatibility + skill gaps), generates a tailored resume and cover letter per job (DOCX + PDF), answers questions over your own documents (RAG), and tracks your applications through a kanban-style funnel.

**Design principle: everything runs locally with zero paid API keys.** LLM keys (OpenAI/Gemini) and aggregator keys (Adzuna) are optional upgrades — every feature degrades gracefully and tells you when it did.

## Architecture

```mermaid
flowchart TB
    UI["Streamlit UI<br/>(dashboard · upload · search · matches · generate · tracker · agent · RAG)"]
    API["FastAPI backend<br/>(REST + Swagger, JWT auth, rate limiting)"]
    SVC["Services<br/>parser · sources · dedupe · matcher · generator · exporter"]
    AGT["Agentic layer<br/>LangGraph manager + 8 nodes"]
    DATA["Data layer<br/>SQLite + SQLAlchemy + Alembic · Chroma vector store"]

    UI -- "HTTP only (never touches DB)" --> API
    API --> SVC
    API --> AGT
    SVC --> DATA
    AGT --> SVC
```

## Quick start (no keys needed)

```bash
git clone <your-repo-url> jobpilot && cd jobpilot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env

# Terminal 1 — API (Swagger at http://localhost:8000/docs)
uvicorn backend.main:app --reload

# Terminal 2 — UI (http://localhost:8501)
streamlit run frontend/app.py
```

Then: **Upload Resume → Search Jobs (fetches live from RemoteOK / Remotive / We Work Remotely / Arbeitnow) → Matches → Generate → Tracker.**

Run tests: `pytest`

Docker: `docker compose -f docker/docker-compose.yml up --build` (API :8000, UI :8501)

Migrations: tables auto-create on first run; for schema changes use
`alembic revision --autogenerate -m "msg" && alembic upgrade head`.

## Job sources (legal only)

| Source | Type | Key needed |
|---|---|---|
| RemoteOK | Official JSON API | No |
| Remotive | Official API | No |
| We Work Remotely | Official RSS | No |
| Arbeitnow | Official API | No |
| Adzuna | Official aggregator API | Yes (free tier) |

**We deliberately do not scrape LinkedIn, Indeed, or Glassdoor** — it violates their terms of service, breaks constantly, and is a liability in a portfolio. Duplicate rule: unique by `job_url`, else by `sha256(company|title|location)` — enforced in code **and** by DB unique constraints.

## Matching

Backends auto-selected, best available first, with graceful fallback:

1. `sbert` — sentence-transformers `all-MiniLM-L6-v2` embeddings + cosine (local, free)
2. `tfidf` — scikit-learn TF-IDF cosine
3. `hashing` — pure-python bag-of-words cosine (zero dependencies, always works)

Skill gaps come from a curated ~150-entry skill lexicon diffed between job description and resume. Force a backend with `MATCHER_BACKEND=sbert|tfidf|hashing`.

## Agentic layer

`POST /agent/run` drives a LangGraph manager graph over 8 single-purpose nodes with typed Pydantic state and per-node graceful failure: **Search, ResumeAnalyzer, Matcher, ResumeWriter, CoverLetter, CompanyResearch, InterviewCoach, CareerAdvisor.** Tasks: `search`, `analyze`, `match`, `write_resume`, `cover_letter`, `company_research`, `interview_coach`, `career_advice`, `full_pipeline`. If `langgraph` is not installed, the identical node functions run sequentially — the response reports which engine ran.

## RAG

Upload resumes / certificates / project docs → chunked into Chroma (persistent, local embeddings) → `POST /rag/ask` retrieves top chunks and answers (LLM if configured, otherwise returns the most relevant passages verbatim). Without `chromadb`, an in-memory token-overlap store keeps the feature functional.

## Environment variables

See `.env.example`. Highlights: `DATABASE_URL`, `SECRET_KEY`, `MATCHER_BACKEND`, `OPENAI_API_KEY` / `GEMINI_API_KEY` (optional), `ADZUNA_APP_ID`/`ADZUNA_APP_KEY` (optional), `JOBPILOT_API_URL` (frontend → API).

## Feature status

| Milestone | Status |
|---|---|
| 1 — Core MVP (upload → ingest → dedupe → match → UI) | ✅ Implemented, tested |
| 2 — Generation (tailored resume, cover letter, analyzer, DOCX+PDF) | ✅ Implemented, tested |
| 3 — Agentic layer (LangGraph manager + 8 nodes) | ✅ Implemented (sequential fallback tested; install `langgraph` for graph engine) |
| 4 — RAG (Chroma + Q&A) | ✅ Implemented (in-memory fallback tested; install `chromadb` for persistence) |
| 5 — Polish (JWT auth, dashboard metrics, tracker, admin) | ✅ Auth/metrics/tracker · ⚠️ admin view is API-level only (`is_admin` flag), no dedicated UI page |

## Honest limitations

- **ATS score is a transparent heuristic** (keyword coverage + structure), not a real ATS simulation — labeled as such in the UI.
- Free sources skew toward **remote/tech roles**; location and experience-level filters are best-effort for them.
- Without an LLM key, generation uses **deterministic templates** and says so — it never pretends template output is AI.
- PDF export uses **ReportLab** (chosen over WeasyPrint to avoid system-library headaches); styling is clean but simple.
- Single-process rate limiting (slowapi); no Redis/Celery — background needs are covered by fast synchronous ingestion at this scale.
- Auth is optional by design: without a token the API serves a seeded single-user account, so the demo works instantly; register/login for real multi-user JWT.

## License

MIT — see [LICENSE](LICENSE).
