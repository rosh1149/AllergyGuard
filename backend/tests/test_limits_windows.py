"""Regression tests for platform compatibility of app.core.limits (Windows & POSIX)."""

from __future__ import annotations

import builtins
import importlib
import sys
from types import SimpleNamespace

import pytest

from app.core import limits


def test_limits_imports_without_resource_module(monkeypatch):
    """Simulates Windows where Python's POSIX-only `resource` module does not exist."""
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "resource":
            raise ModuleNotFoundError("No module named 'resource'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.delitem(sys.modules, "resource", raising=False)
    reloaded = importlib.reload(limits)
    try:
        assert reloaded.resource is None
        stats = reloaded.process_stats()
        assert stats["pid"] > 0
        assert stats["threads"] >= 1
        assert stats["cpu_seconds"] is None
        assert stats["cpu_seconds_ocr_processes"] is None
        assert stats["cpu_average_share"] is None
        assert stats["memory_peak_rss_mb"] is None
    finally:
        monkeypatch.undo()
        importlib.reload(limits)


def test_process_stats_windows_fallback_missing_getloadavg(monkeypatch):
    monkeypatch.setattr(limits, "resource", None)
    monkeypatch.setattr(limits.os, "getloadavg", lambda: (_ for _ in ()).throw(AttributeError("no getloadavg")), raising=False)
    stats = limits.process_stats()
    assert stats["load_average"] is None
    assert stats["cpu_seconds"] is None
    assert stats["memory_peak_rss_mb"] is None
    assert isinstance(stats["uptime_s"], int)


def test_process_stats_posix_resource_supported(monkeypatch):
    fake_self = SimpleNamespace(ru_utime=1.2, ru_stime=0.3, ru_maxrss=20480)
    fake_kids = SimpleNamespace(ru_utime=0.4, ru_stime=0.1, ru_maxrss=10240)
    fake_resource = SimpleNamespace(
        RUSAGE_SELF=0,
        RUSAGE_CHILDREN=-1,
        getrusage=lambda who: fake_self if who == 0 else fake_kids,
    )
    monkeypatch.setattr(limits, "resource", fake_resource)
    monkeypatch.setattr(limits.os, "getloadavg", lambda: (0.5, 0.25, 0.1), raising=False)
    stats = limits.process_stats()
    assert stats["cpu_seconds"] == 1.5
    assert stats["cpu_seconds_ocr_processes"] == 0.5
    assert stats["memory_peak_rss_mb"] == 20.0
    assert stats["load_average"] == [0.5, 0.25, 0.1]
