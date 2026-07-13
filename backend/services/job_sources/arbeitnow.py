"""Arbeitnow — official public job board API (https://www.arbeitnow.com/api/job-board-api)."""
from __future__ import annotations

import datetime as dt
import logging

from backend.services.job_sources.base import JobSource, RawJob

logger = logging.getLogger(__name__)


class ArbeitnowSource(JobSource):
    name = "arbeitnow"
    API = "https://www.arbeitnow.com/api/job-board-api"

    def fetch(self, keywords: str = "", limit: int = 30) -> list[RawJob]:
        try:
            resp = self._get(self.API)
            resp.raise_for_status()
            items = resp.json().get("data", [])
        except Exception as exc:  # noqa: BLE001
            logger.warning("arbeitnow fetch failed: %s", exc)
            return []

        jobs: list[RawJob] = []
        kw = keywords.lower()
        for item in items:
            haystack = " ".join([
                item.get("title", ""), item.get("description", ""),
                " ".join(item.get("tags", []) or []),
            ]).lower()
            if kw and kw not in haystack:
                continue
            posted = None
            if item.get("created_at"):
                try:
                    posted = dt.datetime.fromtimestamp(int(item["created_at"]), dt.timezone.utc)
                except (ValueError, TypeError):
                    posted = None
            jobs.append(RawJob(
                title=item.get("title", "").strip(),
                company=item.get("company_name", "").strip() or "Unknown",
                description=item.get("description", ""),
                location=item.get("location", "") or "",
                remote=bool(item.get("remote")),
                job_url=item.get("url"),
                posted_at=posted,
                source=self.name,
                tags=item.get("tags", []) or [],
            ))
            if len(jobs) >= limit:
                break
        return jobs
