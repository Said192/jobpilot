"""We Work Remotely — official RSS feed (https://weworkremotely.com/remote-jobs.rss)."""
from __future__ import annotations

import datetime as dt
import logging
import re
import xml.etree.ElementTree as ET

from backend.services.job_sources.base import JobSource, RawJob

logger = logging.getLogger(__name__)

TAG_RE = re.compile(r"<[^>]+>")


class WeWorkRemotelySource(JobSource):
    name = "weworkremotely"
    FEED = "https://weworkremotely.com/remote-jobs.rss"

    def fetch(self, keywords: str = "", limit: int = 30) -> list[RawJob]:
        try:
            resp = self._get(self.FEED)
            resp.raise_for_status()
            root = ET.fromstring(resp.text)
        except Exception as exc:  # noqa: BLE001
            logger.warning("weworkremotely fetch failed: %s", exc)
            return []

        jobs: list[RawJob] = []
        kw = keywords.lower()
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            desc_html = item.findtext("description") or ""
            desc = TAG_RE.sub(" ", desc_html)
            if kw and kw not in (title + " " + desc).lower():
                continue
            # WWR titles look like "Company: Job Title"
            company, _, job_title = title.partition(":")
            if not job_title:
                company, job_title = "Unknown", title
            posted = None
            pub = item.findtext("pubDate")
            if pub:
                try:
                    posted = dt.datetime.strptime(pub, "%a, %d %b %Y %H:%M:%S %z")
                except ValueError:
                    posted = None
            region = (item.findtext("region") or "Remote").strip()
            jobs.append(RawJob(
                title=job_title.strip(),
                company=company.strip(),
                description=desc.strip()[:8000],
                location=region,
                remote=True,
                job_url=(item.findtext("link") or "").strip() or None,
                posted_at=posted,
                source=self.name,
            ))
            if len(jobs) >= limit:
                break
        return jobs
