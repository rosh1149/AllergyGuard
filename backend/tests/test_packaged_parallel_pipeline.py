"""Comprehensive tests for the parallel & progressive packaged-food pipeline,
IdentityResolver, EvidenceAggregator, conditional vision, concurrency, and safety invariants.
"""

from __future__ import annotations

import asyncio
import io
import json
import time
from datetime import datetime, timezone

import httpx
from PIL import Image

from app.core.config import get_settings
from app.packaged.barcode import BarcodeObservation, BarcodeScanResult, scan_image_barcodes
from app.packaged.identity import (
    AlertLevel,
    EvidenceAggregator,
    IdentityResolver,
    IdentityState,
)
from app.packaged.images import LoadedImage, deduplicate_loaded_images, load_image
from app.packaged.ocr import OcrObservation, merge_ocr_observations
from app.packaged.off import OffProduct
from app.packaged.orchestrator import (
    AnalysisStateTracker,
    ProcessingState,
    orchestrate_packaged_processing,
)
from app.packaged.vision import LocalHttpVisionProvider, ProductGuess, should_escalate_to_vision
from app.sources.base import AdapterResult, AdapterStatus


def _png_bytes(color=(200, 200, 200), size=(400, 400)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _loaded(color=(200, 200, 200), idx=0) -> LoadedImage:
    return load_image(_png_bytes(color=color), max_bytes=5 * 1024 * 1024, index=idx)


def test_image_validation_hash_and_deduplication():
    raw = _png_bytes((120, 140, 160))
    img1 = load_image(raw, max_bytes=5 * 1024 * 1024, index=0)
    img2 = load_image(raw, max_bytes=5 * 1024 * 1024, index=1)
    img3 = load_image(_png_bytes((50, 60, 70)), max_bytes=5 * 1024 * 1024, index=2)

    assert img1.sha256 == img2.sha256
    assert img1.image_id != img2.image_id
    unique, notes = deduplicate_loaded_images([img1, img2, img3])
    assert len(unique) == 2
    assert img2.is_duplicate is True
    assert img2.duplicate_of_index == 0
    assert len(notes) == 1


def test_multi_image_ocr_merging_preserves_provenance_and_detects_conflicts():
    obs_front = OcrObservation(
        image_id="img_0_aaa",
        image_index=0,
        raw_text="BrandX Dairy-Free Biscuits\nClassic 200g",
        confidence=0.88,
        available=True,
        brand="BrandX",
        product_name="Dairy-Free Biscuits",
        variant="classic",
        net_quantity="200g",
    )
    obs_back = OcrObservation(
        image_id="img_1_bbb",
        image_index=1,
        raw_text="Ingredients: Wheat flour, sugar, whey powder\nContains: Wheat, Milk\nMay contain: Peanuts",
        confidence=0.91,
        available=True,
        ingredients_text="Wheat flour, sugar, whey powder",
        contains_text="Wheat, Milk",
        may_contain_text="Peanuts",
        found_heading=True,
        cropped_or_incomplete=False,
    )
    merged = merge_ocr_observations([obs_front, obs_back])
    assert merged.ocr_available is True
    assert "whey powder" in merged.combined_ingredients_text
    assert merged.contains_declarations == (("img_1_bbb", "Wheat, Milk"),)
    assert merged.may_contain_declarations == (("img_1_bbb", "Peanuts"),)
    assert merged.source_image_ids == ("img_1_bbb",)
    assert any("Conflicting declaration" in c for c in merged.conflicts)


def test_conditional_vision_escalation_rules():
    # 1. Missing barcode -> escalate
    d1 = should_escalate_to_vision(
        has_images=True,
        use_vision=True,
        physical_barcodes=[],
        barcode_lookup_failed=False,
        barcode_product_found=False,
        barcode_product_complete=False,
    )
    assert d1.should_run and d1.reason == "no_physical_barcode"

    # 2. Barcode present, lookup failed -> escalate (must NOT suppress vision!)
    d2 = should_escalate_to_vision(
        has_images=True,
        use_vision=True,
        physical_barcodes=["5000159407236"],
        barcode_lookup_failed=True,
        barcode_product_found=False,
        barcode_product_complete=False,
    )
    assert d2.should_run and d2.reason == "barcode_lookup_failed"

    # 3. Barcode + complete record + corroborating OCR -> skip vision
    d3 = should_escalate_to_vision(
        has_images=True,
        use_vision=True,
        physical_barcodes=["5000159407236"],
        barcode_lookup_failed=False,
        barcode_product_found=True,
        barcode_product_complete=True,
        ocr_brand="BrandX",
        ocr_product_name="Classic Biscuits",
        product_brand="BrandX",
        product_name="Classic Biscuits",
    )
    assert not d3.should_run and d3.reason == "corroborated_by_barcode_and_record"

    # 4. Barcode + record, but OCR conflicts -> escalate
    d4 = should_escalate_to_vision(
        has_images=True,
        use_vision=True,
        physical_barcodes=["5000159407236"],
        barcode_lookup_failed=False,
        barcode_product_found=True,
        barcode_product_complete=True,
        ocr_brand="OtherBrand",
        ocr_product_name="Spicy Noodles",
        product_brand="BrandX",
        product_name="Classic Biscuits",
    )
    assert d4.should_run and d4.reason == "ocr_conflicts_with_barcode_record"


def test_identity_resolver_and_evidence_aggregator_safety():
    prod = OffProduct(
        barcode="5000159407236",
        name="Classic Biscuits",
        brand="BrandX",
        quantity="200 g",
        ingredients_text="wheat flour, sugar, milk powder",
        allergen_codes=["gluten", "milk"],
    )
    empty_ocr = merge_ocr_observations([])

    # PROBABLE (name search only, no physical barcode) -> must NOT authorize product DB evidence
    dec_prob = IdentityResolver().resolve(
        physical_barcodes=[],
        barcode_observations=[],
        barcode_product=None,
        barcode_saved_from=None,
        barcode_lookup_failed=False,
        barcode_failure_msg="",
        search_products=[prod],
        search_query="BrandX Classic Biscuits",
        search_method="name_search",
        search_base_confidence=0.9,
        search_failed_msg="",
        ocr_evidence=empty_ocr,
        vision_guess=ProductGuess(
            is_packaged_food=True,
            brand="BrandX",
            product_name="Classic Biscuits",
            variant="",
            size="",
            barcode_digits="5000159407236",  # AI barcode must NOT become trusted physical barcode
            confidence=0.9,
        ),
        user_product_name="",
        images=[],
    )
    assert dec_prob.state == IdentityState.PROBABLE
    assert dec_prob.authorizes_verified_product_db is False
    sources_prob, notes_prob = EvidenceAggregator().aggregate(
        analysis_id="a1",
        ocr_evidence=empty_ocr,
        identity=dec_prob,
        now=datetime.now(timezone.utc),
    )
    assert sources_prob == []
    assert any("not confirmed" in n.lower() for n in notes_prob)

    # CONFIRMED (physical barcode + record without conflict) -> authorizes product DB evidence
    dec_conf = IdentityResolver().resolve(
        physical_barcodes=["5000159407236"],
        barcode_observations=[
            BarcodeObservation("5000159407236", "EAN13", True, "img_0", 0, "5000159407236", "valid")
        ],
        barcode_product=prod,
        barcode_saved_from=None,
        barcode_lookup_failed=False,
        barcode_failure_msg="",
        search_products=[],
        search_query="",
        search_method="",
        search_base_confidence=0.0,
        search_failed_msg="",
        ocr_evidence=empty_ocr,
        vision_guess=None,
        user_product_name="",
        images=[],
    )
    assert dec_conf.state == IdentityState.CONFIRMED
    assert dec_conf.authorizes_verified_product_db is True
    sources_conf, _ = EvidenceAggregator().aggregate(
        analysis_id="a2",
        ocr_evidence=empty_ocr,
        identity=dec_conf,
        now=datetime.now(timezone.utc),
    )
    assert len(sources_conf) == 1
    assert sources_conf[0].id == "off:5000159407236"


def test_parallel_orchestration_starts_lookup_before_slow_ocr_finishes(monkeypatch):
    events: list[tuple[str, float]] = []
    t0 = time.perf_counter()

    def _fake_barcode(img, image_id="", image_index=0):
        events.append(("barcode_done", time.perf_counter() - t0))
        return BarcodeScanResult(
            observations=(BarcodeObservation("5000159407236", "EAN13", True, image_id, image_index, "5000159407236", "valid"),),
            valid_codes=("5000159407236",),
            available=True,
        )

    def _slow_ocr(img, image_id="", image_index=0):
        events.append(("ocr_start", time.perf_counter() - t0))
        time.sleep(0.25)
        events.append(("ocr_done", time.perf_counter() - t0))
        return OcrObservation(
            image_id=image_id,
            image_index=image_index,
            raw_text="Ingredients: wheat flour, milk",
            confidence=0.9,
            available=True,
            ingredients_text="wheat flour, milk",
            found_heading=True,
            cropped_or_incomplete=False,
        )

    class _FakeAdapter:
        client = object()

        def lookup(self, code):
            events.append(("lookup_start", time.perf_counter() - t0))
            return AdapterResult(
                adapter="open_food_facts",
                status=AdapterStatus.ok,
                sources=[],
                payload=OffProduct(
                    barcode=code,
                    name="Classic Biscuits",
                    brand="BrandX",
                    quantity="200 g",
                    ingredients_text="wheat flour, milk",
                    allergen_codes=["gluten", "milk"],
                ),
                detail=f"Found {code}",
            )

        def search(self, query):
            return AdapterResult(adapter="open_food_facts", status=AdapterStatus.not_found, sources=[], payload=[], detail="none")

    monkeypatch.setattr("app.packaged.orchestrator.scan_image_barcodes", _fake_barcode)
    monkeypatch.setattr("app.packaged.orchestrator.run_ocr_with_provenance", _slow_ocr)

    img = _loaded()
    img.quality_status = "good"
    out = asyncio.run(
        orchestrate_packaged_processing(
            images=[img],
            adapter=_FakeAdapter(),  # type: ignore[arg-type]
            use_vision=True,
        )
    )
    assert out.identity.state == IdentityState.CONFIRMED
    assert out.vision_triggered is False
    lookup_t = next(t for name, t in events if name == "lookup_start")
    ocr_done_t = next(t for name, t in events if name == "ocr_done")
    assert lookup_t < ocr_done_t, "Product lookup must start before slow OCR finishes"


def test_state_tracker_optimistic_locking_and_cancellation():
    tracker = AnalysisStateTracker("analysis-123")
    assert tracker.transition(ProcessingState.VALIDATING, expected_version=1) is True
    assert tracker.version == 2
    # Stale version rejected
    assert tracker.transition(ProcessingState.PROCESSING, expected_version=1) is False
    # Cancel prevents late worker transitions
    tracker.cancel()
    assert tracker.is_cancelled is True
    assert tracker.transition(ProcessingState.COMPLETED) is False


def test_local_http_vision_provider_mock_and_fallback():
    def _handler(req):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "is_packaged_food": True,
                                    "brand": "Parle",
                                    "product_name": "Parle-G",
                                    "variant": "Original",
                                    "size": "100 g",
                                    "barcode_digits": "",
                                    "confidence": 0.87,
                                }
                            )
                        }
                    }
                ]
            },
        )

    # Verify graceful None when URL is empty
    disabled = LocalHttpVisionProvider("", "HuggingFaceTB/SmolVLM2-2.2B-Instruct")
    assert disabled.is_available() is False
    assert disabled.identify_packaged([Image.new("RGB", (32, 32))]) is None

    # Verify HTTP call parsing
    prov = LocalHttpVisionProvider("http://localhost:8090", "HuggingFaceTB/SmolVLM2-2.2B-Instruct")
    orig_client = httpx.Client

    def _mock_httpx_client(*args, **kwargs):
        return orig_client(transport=httpx.MockTransport(_handler), timeout=5.0)

    import app.packaged.vision as vis_mod

    old = vis_mod.httpx.Client
    vis_mod.httpx.Client = _mock_httpx_client  # type: ignore[misc]
    try:
        guess = prov.identify_packaged([Image.new("RGB", (32, 32))])
    finally:
        vis_mod.httpx.Client = old  # type: ignore[misc]

    assert guess is not None
    assert guess.brand == "Parle"
    assert guess.provider == "local_http:HuggingFaceTB/SmolVLM2-2.2B-Instruct"
