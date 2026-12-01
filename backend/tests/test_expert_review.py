"""Tests for independent expert review summary tooling."""

from __future__ import annotations

import csv
from pathlib import Path

from app.evaluation.expert_review import render, summarize_review


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    cols = [
        "set", "case", "input or sources", "context", "allergen",
        "label", "justification", "reviewer agrees (yes/no)", "reviewer note",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def test_unreviewed_sheet_reports_zero_reviewed_and_no_agreement_rate(tmp_path: Path):
    p = tmp_path / "sheet.csv"
    _write_csv(p, [
        {"set": "held-out", "case": "H-I01", "allergen": "milk", "label": "carries"},
        {"set": "dev", "case": "D-01", "allergen": "eggs", "label": "carries"},
    ])
    s = summarize_review(p)
    assert s["total"] == 2
    assert s["reviewed"] == 0
    assert s["pending"] == 2
    assert s["agreement_rate"] is None
    assert "n/a (no rows reviewed)" in render(s)


def test_partial_review_counts_agrees_disagrees_and_pending(tmp_path: Path):
    p = tmp_path / "sheet.csv"
    _write_csv(p, [
        {"set": "held-out", "case": "H-I01", "allergen": "milk", "label": "carries", "reviewer agrees (yes/no)": "yes"},
        {"set": "held-out", "case": "H-I02", "allergen": "milk", "label": "carries",
         "reviewer agrees (yes/no)": "no", "reviewer note": "Should be possible_source"},
        {"set": "dev", "case": "D-01", "allergen": "eggs", "label": "carries"},
    ])
    s = summarize_review(p)
    assert s["total"] == 3
    assert s["reviewed"] == 2
    assert s["pending"] == 1
    assert s["agrees"] == 1
    assert s["disagrees"] == 1
    assert s["agreement_rate"] == 0.5
    assert len(s["disagreements"]) == 1
    assert s["disagreements"][0]["case"] == "H-I02"
