"""RemoteOK — official public JSON API (https://remoteok.com/api)."""
from __future__ import annotations

import datetime as dt
import logging

from backend.services.job_sources.base import JobSource, RawJob

logger = logging.getLogger(__name__)


class RemoteOKSource(JobSource):
    name = "remoteok"
    API = "https://remoteok.com/api"

    def fetch(self, keywords: str = "", limit: int = 30) -> list[RawJob]:
        try:
            resp = self._get(self.API)
            resp.raise_for_status()
            items = resp.json()
        except Exception as exc:  # noqa: BLE001 — degrade gracefully
            logger.warning("remoteok fetch failed: %s", exc)
            return []

        jobs: list[RawJob] = []
        kw = keywords.lower()
        for item in items:
            if not isinstance(item, dict) or "position" not in item:
                continue  # first element is a legal notice
            haystack = " ".join([
                item.get("position", ""), item.get("description", ""),
                " ".join(item.get("tags", []) or []),
            ]).lower()
            if kw and kw not in haystack:
                continue
            posted = None
            if item.get("date"):
                try:
                    posted = dt.datetime.fromisoformat(item["date"].replace("Z", "+00:00"))
                except ValueError:
                    posted = None
            jobs.append(RawJob(
                title=item.get("position", "").strip(),
                company=item.get("company", "").strip() or "Unknown",
                description=item.get("description", ""),
                location=item.get("location", "") or "Remote",
                remote=True,
                salary_text=(f"{item.get('salary_min')}–{item.get('salary_max')}"
                             if item.get("salary_min") else ""),
                job_url=item.get("url"),
                posted_at=posted,
                source=self.name,
                tags=item.get("tags", []) or [],
            ))
            if len(jobs) >= limit:
                break
        return jobs
