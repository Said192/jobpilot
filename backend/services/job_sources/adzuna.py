"""Adzuna — official aggregator API. Optional: enabled only when env keys exist."""
from __future__ import annotations

import datetime as dt
import logging

from backend.config import get_settings
from backend.services.job_sources.base import JobSource, RawJob

logger = logging.getLogger(__name__)


class AdzunaSource(JobSource):
    name = "adzuna"
    requires_key = True
    API = "https://api.adzuna.com/v1/api/jobs/gb/search/1"

    def enabled(self) -> bool:
        s = get_settings()
        return bool(s.adzuna_app_id and s.adzuna_app_key)

    def fetch(self, keywords: str = "", limit: int = 30) -> list[RawJob]:
        s = get_settings()
        params = {
            "app_id": s.adzuna_app_id, "app_key": s.adzuna_app_key,
            "results_per_page": min(limit, 50), "what": keywords or "developer",
            "content-type": "application/json",
        }
        try:
            resp = self._get(self.API, params=params)
            resp.raise_for_status()
            items = resp.json().get("results", [])
        except Exception as exc:  # noqa: BLE001
            logger.warning("adzuna fetch failed: %s", exc)
            return []

        jobs: list[RawJob] = []
        for item in items[:limit]:
            posted = None
            if item.get("created"):
                try:
                    posted = dt.datetime.fromisoformat(item["created"].replace("Z", "+00:00"))
                except ValueError:
                    posted = None
            salary = ""
            if item.get("salary_min"):
                salary = f"{int(item['salary_min'])}–{int(item.get('salary_max') or item['salary_min'])}"
            jobs.append(RawJob(
                title=item.get("title", "").strip(),
                company=(item.get("company") or {}).get("display_name", "Unknown"),
                description=item.get("description", ""),
                location=(item.get("location") or {}).get("display_name", ""),
                remote=False,
                salary_text=salary,
                job_url=item.get("redirect_url"),
                posted_at=posted,
                source=self.name,
            ))
        return jobs
