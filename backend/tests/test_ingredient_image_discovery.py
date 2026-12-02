"""Tests for Automatic Ingredient Image Discovery, Security Validation, Caching, and Admin Controls."""

from __future__ import annotations

import io
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes.ingredient_images import router as img_router
from app.api.routes.profile import router as profile_router
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.images.discovery import IngredientImageDiscoveryService, evaluate_relevance, normalize_ingredient_name
from app.images.providers import ImageCandidate, OpenverseProvider, WikimediaCommonsProvider, is_compatible_license
from app.images.security import ImageSecurityError, validate_and_reencode_bytes, validate_external_url
from app.models import AuditRecord, IngredientImage, IngredientImageStatus, User, UserRole


def _make_png_bytes(w: int = 128, h: int = 128) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color=(34, 139, 34)).save(buf, format="PNG")
    return buf.getvalue()


def test_normalization_and_distinct_concepts():
    p_name, _, _, _ = normalize_ingredient_name("Groundnuts")
    t_name, _, _, _ = normalize_ingredient_name("tree_nuts")
    assert p_name == "peanut"
    assert t_name == "tree nuts"
    assert p_name != t_name
    assert normalize_ingredient_name("Bengal Gram")[0] == "chickpea"
    assert normalize_ingredient_name("Kiwi Fruit")[0] == "kiwi"


def test_license_and_relevance_scoring():
    assert is_compatible_license("CC BY 4.0") is True
    assert is_compatible_license("CC0 1.0") is True
    assert is_compatible_license("All Rights Reserved") is False
    assert is_compatible_license("CC BY-NC 4.0") is False
    assert is_compatible_license("") is False

    good = ImageCandidate(
        provider="openverse",
        image_url="https://example.org/kiwi.png",
        thumbnail_url="https://example.org/kiwi_t.png",
        source_page_url="https://example.org/p",
        title="Kiwi fruit botanical illustration",
        creator="Botanist",
        license_name="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        license_version="4.0",
        attribution="Kiwi by Botanist (CC BY 4.0)",
        width=400,
        height=400,
        image_type="illustration",
    )
    bad_lic = ImageCandidate(**{**good.__dict__, "license_name": "All Rights Reserved"})
    assert evaluate_relevance(good, "kiwi", ["kiwifruit"]) >= 60.0
    assert evaluate_relevance(bad_lic, "kiwi", ["kiwifruit"]) == -1.0


def test_security_ssrf_and_image_validation():
    for bad_url in ("http://example.com/a.png", "https://127.0.0.1/a.png", "https://localhost/a.png", "https://169.254.169.254/x"):
        with pytest.raises(ImageSecurityError):
            validate_external_url(bad_url)

    # Corrupt bytes rejected
    with pytest.raises(ImageSecurityError):
        validate_and_reencode_bytes(b"not-an-image", max_bytes=1024 * 1024)

    # Oversized rejected
    png = _make_png_bytes()
    with pytest.raises(ImageSecurityError):
        validate_and_reencode_bytes(png, max_bytes=10)

    # Tiny tracking pixel rejected
    tiny = _make_png_bytes(16, 16)
    with pytest.raises(ImageSecurityError):
        validate_and_reencode_bytes(tiny, max_bytes=1024 * 1024)

    # Valid PNG re-encoded to safe WebP
    ok = validate_and_reencode_bytes(png, max_bytes=1024 * 1024)
    assert ok.mime_type == "image/webp"
    assert ok.filename.endswith(".webp")
    assert ok.width == 128 and ok.height == 128


def test_provider_parsing_fallback_caching_and_admin_api(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "image_storage_dir", str(tmp_path))
    monkeypatch.setattr(settings, "background_inline", True)

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    test_app = FastAPI()
    test_app.include_router(img_router, prefix="/api")
    test_app.include_router(profile_router, prefix="/api")
    test_app.dependency_overrides[get_db] = override_get_db

    with Session() as db:
        cust = User(email="c@test.local", password_hash=hash_password("pw"), full_name="Cust", role=UserRole.customer)
        admin = User(email="a@test.local", password_hash=hash_password("pw"), full_name="Admin", role=UserRole.admin)
        db.add_all([cust, admin])
        db.commit()
        cust_tok = create_access_token(cust.id, "customer")
        admin_tok = create_access_token(admin.id, "admin")

    # Mock discovery service provider failure -> saves FALLBACK cleanly without blocking profile
    class FailingProvider:
        name = "openverse"
        def search(self, query: str, timeout: float = 10.0):
            raise TimeoutError("simulated timeout")

    class WorkingProvider:
        name = "wikimedia"
        calls = 0
        def search(self, query: str, timeout: float = 10.0):
            self.calls += 1
            return [
                ImageCandidate(
                    provider="wikimedia",
                    image_url="https://upload.wikimedia.org/dragon_fruit.png",
                    thumbnail_url="https://upload.wikimedia.org/dragon_fruit.png",
                    source_page_url="https://commons.wikimedia.org/wiki/File:Dragon_fruit.png",
                    title="Dragon fruit illustration",
                    creator="Illustrator",
                    license_name="CC BY-SA 4.0",
                    license_url="https://creativecommons.org/licenses/by-sa/4.0/",
                    license_version="4.0",
                    attribution="Dragon fruit (CC BY-SA 4.0)",
                    width=300,
                    height=300,
                    image_type="illustration",
                )
            ]

    import app.images.discovery as disc_mod
    from app.images.security import ValidatedImage

    wp = WorkingProvider()
    svc = IngredientImageDiscoveryService(providers={"openverse": FailingProvider(), "wikimedia": wp})

    monkeypatch.setattr(
        disc_mod,
        "download_and_validate_image",
        lambda url, storage_dir, timeout, max_bytes: (
            storage_dir.mkdir(parents=True, exist_ok=True),
            (storage_dir / "dragon.webp").write_bytes(_make_png_bytes()),
            ValidatedImage("dragon.webp", "image/webp", 128, 128, _make_png_bytes()),
        )[-1],
    )

    with Session() as db:
        rec1 = svc.discover_sync(db, "Dragon Fruit")
        assert rec1 is not None
        assert rec1.verification_status == IngredientImageStatus.VALIDATED.value
        assert rec1.provider == "wikimedia"
        assert rec1.license_name == "CC BY-SA 4.0"
        # Second call uses cache, does NOT call provider again
        calls_before = wp.calls
        rec2 = svc.discover_sync(db, "dragon fruit")
        assert rec2 is not None and rec2.id == rec1.id
        assert wp.calls == calls_before

        # If all providers fail for unknown item -> FALLBACK stored
        svc_fail = IngredientImageDiscoveryService(providers={"openverse": FailingProvider()})
        fb = svc_fail.discover_sync(db, "Unicorn Fruit")
        assert fb is not None
        assert fb.is_fallback is True
        assert fb.verification_status == IngredientImageStatus.FALLBACK.value

    with TestClient(test_app) as client:
        # Cached lookup works & file endpoint serves image
        lk = client.get("/api/ingredient-images/lookup?name=dragon+fruit")
        assert lk.status_code == 200
        assert lk.json()["provider"] == "wikimedia"
        assert lk.json()["license_name"] == "CC BY-SA 4.0"
        file_res = client.get(lk.json()["image_url"])
        assert file_res.status_code == 200

        # Fallback SVG endpoint works
        fb_res = client.get("/api/ingredient-images/fallback/fruits?label=Mango")
        assert fb_res.status_code == 200
        assert "image/svg+xml" in fb_res.headers["content-type"]

        # Customer cannot access admin image endpoints
        assert client.get("/api/admin/ingredient-images", headers={"Authorization": f"Bearer {cust_tok}"}).status_code == 403

        # Admin upload replacement + audit log
        up = client.post(
            "/api/admin/ingredient-images/upload?name=dragon+fruit",
            headers={"Authorization": f"Bearer {admin_tok}"},
            files={"file": ("dragon.png", _make_png_bytes(), "image/png")},
        )
        assert up.status_code == 200
        assert up.json()["provider"] == "admin_upload"
        assert up.json()["verification_status"] == "APPROVED"

        # Profile save with custom allergy succeeds even if background discovery hits network-free fallback
        prof = client.put(
            "/api/me/allergy-profile",
            headers={"Authorization": f"Bearer {cust_tok}"},
            json={"allergen_codes": [], "custom_allergies": ["dragon fruit"]},
        )
        assert prof.status_code == 200
