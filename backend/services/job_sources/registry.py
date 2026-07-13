"""Instantiate + register all sources once at import time."""
from backend.services.job_sources.adzuna import AdzunaSource
from backend.services.job_sources.arbeitnow import ArbeitnowSource
from backend.services.job_sources.base import (all_source_names, get_sources,
                                               register)
from backend.services.job_sources.remoteok import RemoteOKSource
from backend.services.job_sources.remotive import RemotiveSource
from backend.services.job_sources.wwr_rss import WeWorkRemotelySource

for _src in (RemoteOKSource(), RemotiveSource(), WeWorkRemotelySource(),
             ArbeitnowSource(), AdzunaSource()):
    register(_src)

__all__ = ["get_sources", "all_source_names"]
