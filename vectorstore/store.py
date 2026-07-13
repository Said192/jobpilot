"""Vector store wrapper for RAG (Milestone 4).

Backend selection (best available first):
  chroma  — persistent ChromaDB with local embeddings
  memory  — pure-python fallback: token-overlap scoring, in-process only

The interface is identical either way, so swapping to FAISS later is a
one-file change.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache

from backend.config import get_settings

logger = logging.getLogger(__name__)

_TOKEN = re.compile(r"[a-z0-9+#.]{2,}")


def chunk_text(text: str, size: int = 700, overlap: int = 100) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return [c for c in chunks if c.strip()]


class VectorStore:
    def __init__(self) -> None:
        self.backend = "memory"
        self._memory: list[dict] = []
        self._chroma = None
        try:
            import chromadb
            client = chromadb.PersistentClient(path=get_settings().vectorstore_dir)
            self._chroma = client.get_or_create_collection("jobpilot_docs")
            self.backend = "chroma"
        except Exception as exc:  # noqa: BLE001
            logger.info("chromadb unavailable (%s) — using in-memory fallback", exc)

    # ------------------------------------------------------------------ #
    def add_document(self, user_id: int, name: str, text: str) -> int:
        chunks = chunk_text(text)
        if self.backend == "chroma":
            base = f"u{user_id}-{name}"
            self._chroma.add(
                ids=[f"{base}-{i}" for i in range(len(chunks))],
                documents=chunks,
                metadatas=[{"user_id": user_id, "name": name}] * len(chunks),
            )
        else:
            for c in chunks:
                self._memory.append({"user_id": user_id, "name": name, "text": c,
                                     "tokens": set(_TOKEN.findall(c.lower()))})
        return len(chunks)

    def query(self, user_id: int, question: str, top_k: int = 4) -> list[dict]:
        if self.backend == "chroma":
            res = self._chroma.query(query_texts=[question], n_results=top_k,
                                     where={"user_id": user_id})
            docs = res.get("documents", [[]])[0]
            metas = res.get("metadatas", [[]])[0]
            dists = res.get("distances", [[]])[0] or [0.0] * len(docs)
            return [{"text": d, "name": m.get("name", "?"),
                     "score": round(1 - dist, 3)}
                    for d, m, dist in zip(docs, metas, dists)]
        q_tokens = set(_TOKEN.findall(question.lower()))
        scored = []
        for item in self._memory:
            if item["user_id"] != user_id:
                continue
            overlap = len(q_tokens & item["tokens"]) / max(1, len(q_tokens))
            if overlap > 0:
                scored.append({"text": item["text"], "name": item["name"],
                               "score": round(overlap, 3)})
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]


@lru_cache(maxsize=1)
def get_store() -> VectorStore:
    return VectorStore()
