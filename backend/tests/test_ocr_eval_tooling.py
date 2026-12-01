"""Tests for OCR evaluation tooling (manifest scaffolding, validation, and metrics)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.evaluation import ocr_eval


def test_cer_and_wer_basics():
    assert ocr_eval.cer("wheat flour, salt", "wheat flour, salt") == 0.0
    assert ocr_eval.wer("wheat flour, salt", "wheat flour, salt") == 0.0
    assert 0.0 < ocr_eval.cer("milk", "mi1k") < 1.0
    assert ocr_eval.wer("butter milk", "butter") == 0.5


def test_init_manifest_scaffolds_and_refuses_overwrite(tmp_path: Path):
    (tmp_path / "p01.jpg").write_bytes(b"fake")
    (tmp_path / "p02.png").write_bytes(b"fake")
    (tmp_path / "notes.txt").write_text("ignore")

    out = ocr_eval.init_manifest(tmp_path)
    assert out == tmp_path / "manifest.json"
    data = json.loads(out.read_text(encoding="utf-8"))
    assert [c["image"] for c in data["cases"]] == ["p01.jpg", "p02.png"]
    assert all(c["reference"] == "" for c in data["cases"])

    with pytest.raises(FileExistsError):
        ocr_eval.init_manifest(tmp_path)


def test_evaluate_dir_rejects_empty_or_untranscribed_manifest(tmp_path: Path):
    (tmp_path / "p01.jpg").write_bytes(b"fake")
    (tmp_path / "manifest.json").write_text(json.dumps({"cases": [{"image": "p01.jpg", "reference": ""}]}))
    with pytest.raises(ValueError, match="missing ground-truth"):
        ocr_eval.evaluate_dir(tmp_path)

    (tmp_path / "manifest.json").write_text(json.dumps({"cases": []}))
    with pytest.raises(ValueError, match="no cases"):
        ocr_eval.evaluate_dir(tmp_path)
