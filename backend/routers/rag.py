"""Milestone 4: document upload + semantic Q&A over a vector store."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from backend.routers.deps import get_current_user
from backend.schemas.core import RagAskRequest
from backend.services.resume_parser import extract_text
from database.models import User
from vectorstore.store import get_store

router = APIRouter(prefix="/rag", tags=["rag"])


@router.post("/documents", status_code=201)
async def add_document(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    if not file.filename:
        raise HTTPException(400, "Missing filename")
    data = await file.read()
    try:
        text = extract_text(file.filename, data)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))
    if not text.strip():
        raise HTTPException(422, "No text extracted")
    store = get_store()
    n_chunks = store.add_document(user_id=user.id, name=file.filename, text=text)
    return {"filename": file.filename, "chunks": n_chunks, "backend": store.backend}


@router.post("/ask")
def ask(req: RagAskRequest, user: User = Depends(get_current_user)):
    store = get_store()
    hits = store.query(user_id=user.id, question=req.question, top_k=req.top_k)
    if not hits:
        return {"answer": "No documents indexed yet — upload some first.",
                "sources": [], "backend": store.backend, "llm_used": False}
    context = "\n---\n".join(h["text"] for h in hits)
    from backend.services import llm
    answer = llm.complete(
        f"Answer using ONLY this context:\n{context}\n\nQuestion: {req.question}",
        system="You answer questions about the user\u2019s own documents. Cite nothing external.")
    if not answer:
        answer = ("(No LLM key configured — returning the most relevant passages.)\n\n"
                  + "\n\n".join(f"• {h['text'][:400]}" for h in hits))
    return {"answer": answer, "sources": [{"name": h["name"], "score": h["score"]} for h in hits],
            "backend": store.backend, "llm_used": bool(llm.provider_available())}
