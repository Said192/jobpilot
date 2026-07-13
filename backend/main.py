"""JobPilot FastAPI application entrypoint.

Run: uvicorn backend.main:app --reload
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import get_settings
from backend.routers import (agent, applications, auth, generate, jobs,
                             matches, rag, resumes)
from database.session import Base, engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)
logger = logging.getLogger("jobpilot")

settings = get_settings()
app = FastAPI(
    title="JobPilot API",
    description="AI Job Search Agent — resumes, legal job sources, matching, "
                "generation, agents, RAG, and application tracking.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

# Optional API rate limiting (slowapi). Skipped silently if not installed.
try:
    from slowapi import Limiter
    from slowapi.errors import RateLimitExceeded
    from slowapi.middleware import SlowAPIMiddleware
    from slowapi.util import get_remote_address
    from starlette.responses import JSONResponse

    limiter = Limiter(key_func=get_remote_address, default_limits=[settings.rate_limit])
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limited(request, exc):  # noqa: ANN001
        return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
except ImportError:
    logger.info("slowapi not installed — rate limiting disabled")


@app.on_event("startup")
def startup() -> None:
    # Alembic owns migrations; create_all is a convenience for first run.
    Base.metadata.create_all(bind=engine)
    logger.info("%s started (db=%s)", settings.app_name, settings.database_url)


@app.get("/health", tags=["meta"])
def health():
    from backend.services.matcher import pick_backend
    from backend.services.llm import provider_available
    return {"status": "ok", "app": settings.app_name,
            "matcher_backend": pick_backend(),
            "llm_provider": provider_available() or "none"}


for r in (resumes.router, jobs.router, matches.router, generate.router,
          applications.router, agent.router, rag.router, auth.router):
    app.include_router(r)
