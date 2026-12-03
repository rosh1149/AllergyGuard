"""Tests for in-memory TTLCache, background task stats/error handling, and Assessment JSON persistence."""

from __future__ import annotations

import time

from app.core import background
from app.core.cache import MISSING, TTLCache
from app.db.session import SessionLocal
from app.models.evidence import Assessment


def test_ttl_cache_expiry_and_eviction():
    cache = TTLCache("unit_test_cache", max_items=2)
    cache.set("a", {"v": 1}, ttl_seconds=60)
    cache.set("b", {"v": 2}, ttl_seconds=60)
    assert cache.get("a") == {"v": 1}  # promotes 'a' so 'b' is LRU
    cache.set("c", {"v": 3}, ttl_seconds=60)
    assert cache.get("b") is MISSING  # evicted
    assert cache.get("a") == {"v": 1}
    assert cache.get("c") == {"v": 3}

    cache.set("short", "val", ttl_seconds=0.02)
    time.sleep(0.05)
    assert cache.get("short") is MISSING
    st = cache.stats()
    assert st["items"] == 1
    assert st["hits"] >= 3
    assert st["misses"] >= 2
    assert st["expired"] >= 1


def test_background_inline_records_completed_and_failed_without_raising():
    before = background.stats()
    ran = []

    def ok_task(db):
        assert db is not None
        ran.append(42)

    def bad_task(db):
        raise RuntimeError("boom")

    background.submit("unit_ok", ok_task)
    background.submit("unit_bad", bad_task)
    after = background.stats()

    assert ran == [42]
    assert after["submitted"] >= before["submitted"] + 2
    assert after["completed"] >= before["completed"] + 1
    assert after["failed"] >= before["failed"] + 1


def test_assessment_evidence_and_result_round_trip_postgres(client):
    payload_outcomes = {"milk": "PRESENT", "peanuts": "NOT_LISTED_IN_VERIFIED_RECORDS"}
    payload_sources = [
        {
            "id": "label-1",
            "type": "label_ocr",
            "reference": "front-back",
            "verification": "label_photo",
            "as_of": "2026-12-03T00:00:00Z",
            "ingredients": "wheat flour, milk solids, salt",
        }
    ]
    payload_result = {
        "overall_outcome": "PRESENT",
        "outcomes": payload_outcomes,
        "limitations": [],
        "knowledge_version": 1,
    }
    payload_trace = [{"stage": "ocr", "ms": 12}, {"stage": "assess", "ms": 3}]

    with SessionLocal() as db:
        row = Assessment(
            kind="packaged",
            label="Test Biscuit",
            overall_outcome="PRESENT",
            outcomes=payload_outcomes,
            sources=payload_sources,
            knowledge_version=1,
            result=payload_result,
            trace=payload_trace,
            duration_ms=15,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        row_id = row.id

    with SessionLocal() as db:
        loaded = db.get(Assessment, row_id)
        assert loaded is not None
        assert loaded.overall_outcome == "PRESENT"
        assert loaded.outcomes == payload_outcomes
        assert loaded.sources == payload_sources
        assert loaded.result == payload_result
        assert loaded.trace == payload_trace
        assert loaded.knowledge_version == 1
        db.delete(loaded)
        db.commit()
