from backend.services.matcher import pick_backend, score_jobs, skill_gap


def test_scores_in_range_and_ordered_sensibly():
    resume = "Python developer, FastAPI, SQL, Docker, REST APIs"
    jobs = [
        "Senior Python engineer: FastAPI, SQL, Docker required",
        "Marketing manager: SEO, copywriting, brand strategy",
    ]
    backend, scores = score_jobs(resume, jobs)
    assert backend in ("sbert", "tfidf", "hashing")
    assert all(0 <= s <= 100 for s in scores)
    assert scores[0] > scores[1], "relevant job must outscore irrelevant one"


def test_skill_gap():
    matched, missing = skill_gap(["Python", "SQL"],
                                 "Need Python, Kubernetes and SQL experience")
    assert "Python" in matched and "SQL" in matched
    assert "Kubernetes" in missing


def test_empty_jobs():
    _, scores = score_jobs("anything", [])
    assert scores == []


def test_pick_backend_returns_valid():
    assert pick_backend() in ("sbert", "tfidf", "hashing")
