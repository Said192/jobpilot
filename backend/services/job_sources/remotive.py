"""Remotive — official public API (https://remotive.com/api/remote-jobs)."""
from __future__ import annotations

import datetime as dt
import logging

from backend.services.job_sources.base import JobSource, RawJob

logger = logging.getLogger(__name__)


class RemotiveSource(JobSource):
    name = "remotive"
    API = "https://remotive.com/api/remote-jobs"

    def fetch(self, keywords: str = "", limit: int = 30) -> list[RawJob]:
        params = {"limit": limit}
        if keywords:
            params["search"] = keywords
        try:
            resp = self._get(self.API, params=params)
            resp.raise_for_status()
            items = resp.json().get("jobs", [])
        except Exception as exc:  # noqa: BLE001
            logger.warning("remotive fetch failed: %s", exc)
            return []

        jobs: list[RawJob] = []
        for item in items[:limit]:
            posted = None
            if item.get("publication_date"):
                try:
                    posted = dt.datetime.fromisoformat(item["publication_date"])
                except ValueError:
                    posted = None
            jobs.append(RawJob(
                title=item.get("title", "").strip(),
                company=item.get("company_name", "").strip() or "Unknown",
                description=item.get("description", ""),
                location=item.get("candidate_required_location", "") or "Remote",
                remote=True,
                salary_text=item.get("salary", "") or "",
                experience_level="",
                job_url=item.get("url"),
                posted_at=posted,
                source=self.name,
                tags=item.get("tags", []) or [],
            ))
        return jobs
