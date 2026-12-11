"""Tests for zero-budget SearXNG search, SSRF URL guards, manufacturer priority,
and strict free-only OpenRouter enforcement.
"""

from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.llm import OpenRouterService
from app.sources.base import AdapterStatus
from app.sources.web import (
    ProductIdentity,
    SearxngSearch,
    WebSearchAdapter,
    fetch_page,
    search_provider,
    validate_public_http_url,
)


def test_searxng_search_parses_deduplicates_and_caches():
    calls = {"n": 0}

    def _handler(req):
        calls["n"] += 1
        assert "/search" in str(req.url)
        assert req.url.params.get("format") == "json"
        return httpx.Response(
            200,
            json={
                "results": [
                    {"url": "https://parleproducts.example/parle-g", "title": "Parle-G Original"},
                    {"url": "https://parleproducts.example/parle-g", "title": "Duplicate"},
                    {"url": "https://shop.example/parle-g", "title": "Shop Parle-G"},
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(_handler), timeout=5.0)
    provider = SearxngSearch("http://searxng:8080", cache=None)
    res = provider.search(client, "Parle-G ingredients")
    assert res == [
        ("https://parleproducts.example/parle-g", "Parle-G Original"),
        ("https://shop.example/parle-g", "Shop Parle-G"),
    ]
    assert calls["n"] == 1


def test_searxng_error_and_empty_distinction():
    def _empty(req):
        return httpx.Response(200, json={"results": []})

    def _rate_limit(req):
        return httpx.Response(429, text="slow down")

    def _malformed(req):
        return httpx.Response(200, text="not-json")

    def _timeout(req):
        raise httpx.ReadTimeout("timeout", request=req)

    p = SearxngSearch("http://searxng:8080", cache=None)
    assert p.search(httpx.Client(transport=httpx.MockTransport(_empty)), "x") == []

    for handler, expected_status in (
        (_rate_limit, AdapterStatus.rate_limited),
        (_malformed, AdapterStatus.malformed),
        (_timeout, AdapterStatus.unavailable),
    ):
        adapter = WebSearchAdapter(
            httpx.Client(transport=httpx.MockTransport(handler)),
            p,
            sites=[],
        )
        out = adapter.fetch(ProductIdentity(brand="Acme", name="Biscuits"))
        assert out.status == expected_status


def test_ssrf_blocks_private_loopback_and_unsafe_redirects():
    for bad in (
        "file:///etc/passwd",
        "http://localhost:8000/api/health",
        "http://127.0.0.1:5432/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/admin",
        "http://192.168.1.1/",
        "http://searxng.internal/search",
    ):
        try:
            validate_public_http_url(bad)
            assert False, f"Expected SSRF block for {bad}"
        except Exception as exc:
            assert "AdapterError" in type(exc).__name__

    # Unsafe redirect target (public -> 127.0.0.1) must be blocked
    def _redirect_handler(req):
        return httpx.Response(302, headers={"Location": "http://127.0.0.1:8000/secret"})

    try:
        fetch_page(httpx.Client(transport=httpx.MockTransport(_redirect_handler)), "https://public.example/item")
        assert False, "Expected redirect SSRF block"
    except Exception as exc:
        assert "AdapterError" in type(exc).__name__


def test_web_search_prioritizes_approved_manufacturer_domains():
    html_mfr = "<html><head><title>Parle-G Original</title></head><body>Ingredients: Wheat flour, sugar, milk solids.</body></html>"
    html_web = "<html><head><title>Parle-G Original</title></head><body>Ingredients: Wheat flour, sugar.</body></html>"

    def _handler(req):
        url = str(req.url)
        if "searxng" in url:
            return httpx.Response(
                200,
                json={
                    "results": [
                        {"url": "https://blog.example/parle-g", "title": "Parle-G Original"},
                        {"url": "https://parle.example/parle-g", "title": "Parle-G Original"},
                    ]
                },
            )
        if "parle.example" in url:
            return httpx.Response(200, text=html_mfr, headers={"content-type": "text/html"})
        return httpx.Response(200, text=html_web, headers={"content-type": "text/html"})

    client = httpx.Client(transport=httpx.MockTransport(_handler))
    adapter = WebSearchAdapter(
        client,
        SearxngSearch("http://searxng:8080", cache=None),
        sites=[("parle", "parle.example", "")],
        max_pages=2,
    )
    res = adapter.fetch(ProductIdentity(brand="Parle", name="Parle-G Original"))
    assert res.status == AdapterStatus.ok
    assert res.sources[0].id.startswith("mfr:")
    assert "parle.example" in (res.sources[0].url or "")


def test_search_provider_disabled_without_searxng_url(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "web_search_enabled", True)
    monkeypatch.setattr(s, "web_search_provider", "searxng")
    monkeypatch.setattr(s, "searxng_base_url", "")
    assert search_provider() is None

    monkeypatch.setattr(s, "searxng_base_url", "http://localhost:8888")
    assert isinstance(search_provider(), SearxngSearch)


def test_openrouter_strict_free_only_and_daily_budget(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "openrouter_api_key", "sk-or-v1-test")
    monkeypatch.setattr(s, "llm_provider", "openrouter")
    monkeypatch.setattr(s, "openrouter_enabled", True)
    monkeypatch.setattr(s, "openrouter_free_only", True)

    assert OpenRouterService.is_free_model("openrouter/free") is True
    assert OpenRouterService.is_free_model("meta-llama/llama-3.3-70b-instruct:free") is True
    assert OpenRouterService.is_free_model("anthropic/claude-3.5-sonnet") is False
    assert OpenRouterService.is_free_model("openrouter/free:online") is False

    # Paid model rejected when openrouter_free_only=True
    monkeypatch.setattr(s, "openrouter_model", "anthropic/claude-3.5-sonnet")
    svc = OpenRouterService()
    assert svc.is_available() is False
    assert svc.generate_explanation("{}", "sys") is None

    # Daily budget enforcement
    monkeypatch.setattr(s, "openrouter_model", "openrouter/free")
    monkeypatch.setattr(s, "openrouter_daily_limit", 1)
    svc2 = OpenRouterService()
    monkeypatch.setattr(
        svc2,
        "_http_client",
        lambda timeout: httpx.Client(
            transport=httpx.MockTransport(
                lambda req: httpx.Response(200, json={"choices": [{"message": {"content": "Milk is Present. Confirm with manufacturer."}}]})
            ),
            timeout=timeout,
        ),
    )
    assert svc2.generate_explanation("{}", "sys") is not None
    # Second call on same UTC day exceeds daily limit of 1
    assert svc2.generate_explanation("{}", "sys") is None


def test_source_domain_classification_filters_social_and_recipes():
    from app.sources.web import classify_source_domain

    sites = [("amul", "amul.com")]
    assert classify_source_domain("https://amul.com/products/butter", "Amul", sites) == "official_manufacturer"
    assert classify_source_domain("https://www.parleproducts.com/brands/parle-g", "Parle", []) == "official_manufacturer"
    assert classify_source_domain("https://www.amazon.in/dp/B08DP1166R", "Parle", []) == "retailer"
    assert classify_source_domain("https://www.youtube.com/watch?v=123", "MTR", []) == "social_video"
    assert classify_source_domain("https://hebbarskitchen.com/instant-dosa-mix-recipe/", "MTR", []) == "recipe_blog"


def test_mixed_products_finalize_builds_valid_conflict(monkeypatch):
    from types import SimpleNamespace
    from app.core.timing import StageTimer
    from app.engine.assess import assess
    from app.engine.types import AllergyProfile, AnalysisContext
    from app.evaluation.seed_kb import build_kb
    from app.models.common import utcnow
    from app.packaged.identity import IdentityDecision, IdentityState
    from app.packaged.ocr import MergedOcrEvidence
    from app.packaged.orchestrator import AnalysisStateTracker, OrchestratedOutcome, ProcessingState
    from app.packaged.pipeline import _finalize_packaged_analysis

    kb = build_kb()
    monkeypatch.setattr(
        "app.packaged.pipeline.analyze_for_user",
        lambda db, user, sources, ctx, **kw: assess(kb, [], AllergyProfile(allergen_codes={"milk"}), ctx),
    )
    orch = OrchestratedOutcome(
        analysis_id="a-mix",
        processing_state=ProcessingState.IDENTITY_AMBIGUOUS,
        version=1,
        unique_images=(),
        dedup_notes=(),
        physical_barcodes=(),
        barcode_observations=(),
        barcode_available=True,
        ocr_evidence=MergedOcrEvidence(ocr_available=True),
        vision_guess=None,
        vision_triggered=False,
        vision_reason="",
        identity=IdentityDecision(
            state=IdentityState.MIXED_PRODUCTS,
            method="mixed_products",
            confidence=0.0,
            reasons=("Photos appear to show different products.",),
            detected_products=("Soup Mix", "Sesame Crackers"),
        ),
        step_events=(),
    )
    out = _finalize_packaged_analysis(
        db=SimpleNamespace(),
        user=SimpleNamespace(id=1, allergen_codes=["milk"], custom_allergens=[]),
        images=[],
        product_name="",
        web=None,
        orch=orch,
        tracker=AnalysisStateTracker(),
        timer=StageTimer(),
        now=utcnow(),
    )
    assert out.identity_state == "MIXED_PRODUCTS"
    assert len(out.result.conflicts) == 1
    assert out.result.conflicts[0].kind == "mixed_products"
