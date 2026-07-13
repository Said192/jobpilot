"""Base class + registry for job sources.

Every source is free/legal (official API or RSS). No LinkedIn/Indeed/Glassdoor
scraping — that violates their terms of service.
"""
from __future__ import annotations

import abc
import datetime as dt
import logging
from dataclasses import dataclass, field

import httpx

logger = logging.getLogger(__name__)

USER_AGENT = "JobPilot/1.0 (+https://github.com/yourname/jobpilot; portfolio project)"
TIMEOUT = httpx.Timeout(15.0)


@dataclass
class RawJob:
    """Normalized job record produced by every source."""
    title: str
    company: str
    description: str = ""
    location: str = ""
    remote: bool = False
    salary_text: str = ""
    experience_level: str = ""
    job_url: str | None = None
    posted_at: dt.datetime | None = None
    source: str = ""
    tags: list[str] = field(default_factory=list)


class JobSource(abc.ABC):
    """A single legal job source. Subclasses implement fetch()."""

    name: str = "base"
    requires_key: bool = False

    def enabled(self) -> bool:
        return True

    @abc.abstractmethod
    def fetch(self, keywords: str = "", limit: int = 30) -> list[RawJob]:
        """Fetch jobs. Must never raise for network errors — return [] and log."""

    def _get(self, url: str, **kwargs) -> httpx.Response:
        headers = kwargs.pop("headers", {})
        headers.setdefault("User-Agent", USER_AGENT)
        with httpx.Client(timeout=TIMEOUT, follow_redirects=True) as client:
            return client.get(url, headers=headers, **kwargs)


_REGISTRY: dict[str, JobSource] = {}


def register(source: JobSource) -> None:
    _REGISTRY[source.name] = source


def get_sources(names: list[str] | None = None) -> list[JobSource]:
    """Return enabled sources, optionally filtered by name."""
    sources = list(_REGISTRY.values())
    if names:
        wanted = {n.lower() for n in names}
        sources = [s for s in sources if s.name.lower() in wanted]
    return [s for s in sources if s.enabled()]


def all_source_names() -> list[str]:
    return sorted(_REGISTRY)
