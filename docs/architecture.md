# JobPilot — Architecture Notes

## Layering rule
Streamlit (frontend/) speaks HTTP to FastAPI (backend/) via `frontend/api_client.py`.
The UI never imports SQLAlchemy or touches the DB. Routers are thin; logic lives in
`backend/services/`; the agent graph (`agents/`) reuses those same services.

## Request flow (match)
1. `GET /matches/{resume_id}` loads resume + latest 500 jobs.
2. `services.matcher.score_jobs` picks the best available backend
   (sbert → tfidf → hashing) and returns 0–100 cosine scores.
3. `skill_gap` diffs lexicon skills in the job text vs. resume skills.
4. Results sorted, top-k returned with matched/missing skill lists.

## De-duplication
`services.dedupe.dedupe_hash = sha256(norm(company)|norm(title)|norm(location))`.
Checked before insert AND enforced by unique constraints on `jobs.job_url`
and `jobs.dedupe_hash`, with IntegrityError handled for races.

## Failure philosophy
Every external boundary degrades, never crashes:
- job source network error → source returns [] and logs
- missing LLM key → deterministic template + explicit note
- missing sentence-transformers → tfidf → hashing
- missing langgraph → sequential execution of the same nodes
- missing chromadb → in-memory retrieval

## ER diagram
```mermaid
erDiagram
    users ||--o{ resumes : has
    users ||--o{ applications : has
    users ||--o{ search_history : has
    users ||--o{ settings : has
    companies ||--o{ jobs : posts
    jobs ||--o{ applications : receives
    applications ||--o{ cover_letters : produces
    resumes ||--o{ applications : used_in
```
