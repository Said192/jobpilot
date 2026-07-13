"""Resume ↔ job matching.

Backends (auto-selected, best available first):
  1. sbert   — sentence-transformers embeddings (best quality, local, free)
  2. tfidf   — scikit-learn TF-IDF cosine (good, light)
  3. hashing — pure-python hashed bag-of-words cosine (zero deps, always works)

Score = cosine similarity mapped to 0–100. Skill gaps = lexicon skills present
in the job description but absent from the resume.
"""
from __future__ import annotations

import logging
import math
import re
from collections import Counter
from functools import lru_cache

from backend.config import get_settings
from backend.services.resume_parser import extract_skills

logger = logging.getLogger(__name__)

_TOKEN = re.compile(r"[a-z0-9+#.]{2,}")


def _tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


# --------------------------------------------------------------------------- #
# Backends
# --------------------------------------------------------------------------- #
def _hashing_similarity(a: str, b: str) -> float:
    ca, cb = Counter(_tokenize(a)), Counter(_tokenize(b))
    common = set(ca) & set(cb)
    num = sum(ca[t] * cb[t] for t in common)
    den = math.sqrt(sum(v * v for v in ca.values())) * math.sqrt(sum(v * v for v in cb.values()))
    return num / den if den else 0.0


@lru_cache(maxsize=1)
def _load_sbert():
    from sentence_transformers import SentenceTransformer  # lazy import
    return SentenceTransformer(get_settings().embedding_model)


def _sbert_scores(resume_text: str, job_texts: list[str]) -> list[float]:
    model = _load_sbert()
    vecs = model.encode([resume_text] + job_texts, normalize_embeddings=True)
    resume_vec, job_vecs = vecs[0], vecs[1:]
    return [float(resume_vec @ jv) for jv in job_vecs]


def _tfidf_scores(resume_text: str, job_texts: list[str]) -> list[float]:
    from sklearn.feature_extraction.text import TfidfVectorizer  # lazy import
    from sklearn.metrics.pairwise import cosine_similarity
    matrix = TfidfVectorizer(stop_words="english").fit_transform([resume_text] + job_texts)
    return cosine_similarity(matrix[0:1], matrix[1:])[0].tolist()


def _hashing_scores(resume_text: str, job_texts: list[str]) -> list[float]:
    return [_hashing_similarity(resume_text, jt) for jt in job_texts]


def pick_backend() -> str:
    preferred = get_settings().matcher_backend
    order = [preferred] if preferred in ("sbert", "tfidf", "hashing") else ["sbert", "tfidf", "hashing"]
    for name in order:
        if name == "hashing":
            return name
        try:
            __import__("sentence_transformers" if name == "sbert" else "sklearn")
            return name
        except ImportError:
            continue
    return "hashing"


def score_jobs(resume_text: str, job_texts: list[str]) -> tuple[str, list[float]]:
    """Return (backend_used, scores 0–100)."""
    if not job_texts:
        return pick_backend(), []
    backend = pick_backend()
    fn = {"sbert": _sbert_scores, "tfidf": _tfidf_scores, "hashing": _hashing_scores}[backend]
    try:
        raw = fn(resume_text, job_texts)
    except Exception as exc:  # noqa: BLE001 — never break the request
        logger.warning("matcher backend %s failed (%s); falling back to hashing", backend, exc)
        backend, raw = "hashing", _hashing_scores(resume_text, job_texts)
    return backend, [round(max(0.0, min(1.0, s)) * 100, 1) for s in raw]


def skill_gap(resume_skills: list[str], job_text: str) -> tuple[list[str], list[str]]:
    """Return (matched_skills, missing_skills) for a job description."""
    job_skills = set(extract_skills(job_text))
    resume_set = {s.lower() for s in resume_skills}
    matched = sorted(s for s in job_skills if s.lower() in resume_set)
    missing = sorted(s for s in job_skills if s.lower() not in resume_set)
    return matched, missing
