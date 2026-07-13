"""Source parsing tested against canned payloads — no network in unit tests."""
import httpx

from backend.services.job_sources.remoteok import RemoteOKSource
from backend.services.job_sources.remotive import RemotiveSource
from backend.services.job_sources.wwr_rss import WeWorkRemotelySource

REMOTEOK = [
    {"legal": "notice"},
    {"position": "Python Dev", "company": "Acme", "description": "python stuff",
     "tags": ["python"], "url": "https://remoteok.com/j/1", "date": "2026-07-01T00:00:00+00:00"},
]
REMOTIVE = {"jobs": [{"title": "Data Engineer", "company_name": "Beta",
                      "description": "spark etl", "url": "https://remotive.com/j/2",
                      "publication_date": "2026-07-02T00:00:00"}]}
WWR = """<?xml version="1.0"?><rss><channel>
<item><title>Gamma: Backend Engineer</title>
<description>&lt;p&gt;Go and Python&lt;/p&gt;</description>
<link>https://weworkremotely.com/j/3</link>
<pubDate>Wed, 01 Jul 2026 10:00:00 +0000</pubDate><region>Anywhere</region></item>
</channel></rss>"""


def _patch(monkeypatch, source, payload, is_text=False):
    def fake_get(self, url, **kw):
        resp = httpx.Response(200, text=payload) if is_text else httpx.Response(200, json=payload)
        resp._request = httpx.Request("GET", url)
        return resp
    monkeypatch.setattr(type(source), "_get", fake_get)


def test_remoteok_parsing(monkeypatch):
    src = RemoteOKSource()
    _patch(monkeypatch, src, REMOTEOK)
    jobs = src.fetch(keywords="python")
    assert len(jobs) == 1
    assert jobs[0].company == "Acme" and jobs[0].remote


def test_remotive_parsing(monkeypatch):
    src = RemotiveSource()
    _patch(monkeypatch, src, REMOTIVE)
    jobs = src.fetch()
    assert jobs[0].title == "Data Engineer"


def test_wwr_rss_parsing(monkeypatch):
    src = WeWorkRemotelySource()
    _patch(monkeypatch, src, WWR, is_text=True)
    jobs = src.fetch()
    assert jobs[0].company == "Gamma"
    assert jobs[0].title == "Backend Engineer"
    assert "<p>" not in jobs[0].description


def test_source_network_failure_returns_empty(monkeypatch):
    src = RemotiveSource()
    def boom(self, url, **kw):
        raise httpx.ConnectError("no network")
    monkeypatch.setattr(type(src), "_get", boom)
    assert src.fetch() == []
