"""All frontend → backend HTTP calls live here. The UI never touches the DB."""
from __future__ import annotations

import os
from typing import Any

import httpx

API = os.environ.get("JOBPILOT_API_URL", "http://localhost:8000")
TIMEOUT = httpx.Timeout(120.0)


def _client() -> httpx.Client:
    return httpx.Client(base_url=API, timeout=TIMEOUT)


def _handle(resp: httpx.Response) -> Any:
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:  # noqa: BLE001
            detail = resp.text
        raise RuntimeError(f"API {resp.status_code}: {detail}")
    return resp.json()


def health() -> dict:
    with _client() as c:
        return _handle(c.get("/health"))


def upload_resume(filename: str, data: bytes) -> dict:
    with _client() as c:
        return _handle(c.post("/resumes", files={"file": (filename, data)}))


def list_resumes() -> list[dict]:
    with _client() as c:
        return _handle(c.get("/resumes"))


def analyze_resume(resume_id: int, job_id: int | None = None) -> dict:
    params = {"job_id": job_id} if job_id else {}
    with _client() as c:
        return _handle(c.get(f"/resumes/{resume_id}/analyze", params=params))


def sources() -> dict:
    with _client() as c:
        return _handle(c.get("/jobs/sources"))


def ingest(filters: dict) -> dict:
    with _client() as c:
        return _handle(c.post("/jobs/ingest", json=filters))


def list_jobs(**params) -> list[dict]:
    with _client() as c:
        return _handle(c.get("/jobs", params={k: v for k, v in params.items() if v not in ("", None)}))


def get_job(job_id: int) -> dict:
    with _client() as c:
        return _handle(c.get(f"/jobs/{job_id}"))


def match(resume_id: int, top_k: int = 20, min_score: float = 0) -> dict:
    with _client() as c:
        return _handle(c.get(f"/matches/{resume_id}", params={"top_k": top_k, "min_score": min_score}))


def generate(resume_id: int, job_id: int, kind: str, tone: str = "professional") -> dict:
    with _client() as c:
        return _handle(c.post("/generate", json={"resume_id": resume_id, "job_id": job_id,
                                                 "kind": kind, "tone": tone}))


def applications(status: str = "") -> list[dict]:
    with _client() as c:
        return _handle(c.get("/applications", params={"status": status} if status else {}))


def create_application(job_id: int, status: str, notes: str = "", resume_id: int | None = None) -> dict:
    with _client() as c:
        return _handle(c.post("/applications", json={"job_id": job_id, "status": status,
                                                     "notes": notes, "resume_id": resume_id}))


def update_application(app_id: int, job_id: int, status: str, notes: str = "") -> dict:
    with _client() as c:
        return _handle(c.patch(f"/applications/{app_id}", json={"job_id": job_id,
                                                                "status": status, "notes": notes}))


def metrics() -> dict:
    with _client() as c:
        return _handle(c.get("/applications/metrics/summary"))


def agent_run(task: str, resume_id: int | None = None, job_id: int | None = None,
              query: str = "") -> dict:
    with _client() as c:
        return _handle(c.post("/agent/run", json={"task": task, "resume_id": resume_id,
                                                  "job_id": job_id, "query": query}))


def rag_upload(filename: str, data: bytes) -> dict:
    with _client() as c:
        return _handle(c.post("/rag/documents", files={"file": (filename, data)}))


def rag_ask(question: str, top_k: int = 4) -> dict:
    with _client() as c:
        return _handle(c.post("/rag/ask", json={"question": question, "top_k": top_k}))
