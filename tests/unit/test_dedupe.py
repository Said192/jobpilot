from backend.services.dedupe import dedupe_hash, ingest_jobs
from backend.services.job_sources.base import RawJob


def _raw(**kw):
    base = dict(title="Python Dev", company="Acme", location="Remote",
                source="test", job_url=None)
    base.update(kw)
    return RawJob(**base)


def test_hash_normalizes_case_and_spaces():
    a = dedupe_hash("Acme", "Python  Dev", "Remote")
    b = dedupe_hash("acme ", "python dev", " REMOTE")
    assert a == b


def test_ingest_skips_duplicates(db):
    inserted, dupes = ingest_jobs(db, [_raw(), _raw()])
    assert (inserted, dupes) == (1, 1)
    # same job again in a second batch
    inserted2, dupes2 = ingest_jobs(db, [_raw()])
    assert (inserted2, dupes2) == (0, 1)


def test_ingest_dedupes_by_url(db):
    j1 = _raw(title="Role A", job_url="https://x.test/1")
    j2 = _raw(title="Role B", job_url="https://x.test/1")  # different title, same URL
    inserted, dupes = ingest_jobs(db, [j1, j2])
    assert inserted == 1 and dupes == 1
