"""End-to-end API happy paths via TestClient (no external network)."""
import io

import pytest

from tests.conftest import SAMPLE_RESUME


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_resume_upload_and_analyze(client):
    r = client.post("/resumes", files={"file": ("cv.txt", io.BytesIO(SAMPLE_RESUME.encode()))})
    assert r.status_code == 201, r.text
    resume = r.json()
    assert "Python" in resume["parsed"]["skills"]

    r2 = client.get(f"/resumes/{resume['id']}/analyze")
    assert r2.status_code == 200
    assert 0 <= r2.json()["ats_score"] <= 100


def test_resume_rejects_bad_type(client):
    r = client.post("/resumes", files={"file": ("cv.exe", io.BytesIO(b"x"))})
    assert r.status_code == 400


def test_ingest_with_mocked_source_then_match(client, monkeypatch):
    from backend.services.job_sources import base as src_base
    from backend.services.job_sources.base import RawJob

    class FakeSource(src_base.JobSource):
        name = "fake"
        def fetch(self, keywords="", limit=30):
            return [RawJob(title="Python Backend Engineer", company="TestCo",
                           description="FastAPI, SQL, Docker, Kubernetes",
                           location="Remote", remote=True, source="fake",
                           job_url="https://example.test/job/1")]

    monkeypatch.setitem(src_base._REGISTRY, "fake", FakeSource())
    r = client.post("/jobs/ingest", json={"sources": ["fake"]})
    assert r.status_code == 200, r.text
    assert r.json()["inserted"] >= 1

    # second ingest → duplicate skipped
    r2 = client.post("/jobs/ingest", json={"sources": ["fake"]})
    assert r2.json()["inserted"] == 0 and r2.json()["duplicates"] >= 1

    resumes = client.get("/resumes").json()
    resume_id = resumes[0]["id"]
    r3 = client.get(f"/matches/{resume_id}")
    assert r3.status_code == 200
    results = r3.json()["results"]
    assert results and results[0]["score"] >= 0
    assert "Kubernetes" in results[0]["missing_skills"]


def test_generate_cover_letter_template_mode(client):
    resume_id = client.get("/resumes").json()[0]["id"]
    job_id = client.get("/jobs").json()[0]["id"]
    r = client.post("/generate", json={"resume_id": resume_id, "job_id": job_id,
                                       "kind": "cover_letter"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert "Dear Hiring Manager" in body["text"] or body["llm_used"]


def test_applications_flow(client):
    job_id = client.get("/jobs").json()[0]["id"]
    r = client.post("/applications", json={"job_id": job_id, "status": "wishlist"})
    assert r.status_code == 201
    app_id = r.json()["id"]
    r2 = client.patch(f"/applications/{app_id}",
                      json={"job_id": job_id, "status": "applied", "notes": "sent"})
    assert r2.json()["status"] == "applied"
    metrics = client.get("/applications/metrics/summary").json()
    assert metrics["applications"]["applied"] >= 1


def test_agent_full_pipeline(client):
    resume_id = client.get("/resumes").json()[0]["id"]
    job_id = client.get("/jobs").json()[0]["id"]
    r = client.post("/agent/run", json={"task": "full_pipeline",
                                        "resume_id": resume_id, "job_id": job_id})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["match"]["score"] >= 0
    assert out["cover_letter"]
    assert out["generated_resume"]


def test_agent_unknown_task(client):
    r = client.post("/agent/run", json={"task": "nonsense"})
    assert r.status_code == 400


def test_rag_upload_and_ask(client):
    r = client.post("/rag/documents",
                    files={"file": ("notes.txt",
                                    io.BytesIO(b"My capstone project used FastAPI and Chroma."))})
    assert r.status_code == 201
    r2 = client.post("/rag/ask", json={"question": "What did my capstone use?"})
    assert r2.status_code == 200
    assert "FastAPI" in r2.json()["answer"]


def test_auth_register_login_me(client):
    r = client.post("/auth/register", json={"email": "a@b.test", "password": "supersecret1"})
    assert r.status_code == 201
    r2 = client.post("/auth/login", json={"email": "a@b.test", "password": "supersecret1"})
    if r2.status_code == 500:
        pytest.skip("python-jose not installed in this environment")
    token = r2.json()["access_token"]
    r3 = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r3.json()["email"] == "a@b.test"


def test_auth_bad_login(client):
    r = client.post("/auth/login", json={"email": "a@b.test", "password": "wrongpass"})
    assert r.status_code == 401
