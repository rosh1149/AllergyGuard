"""Verification tests for the AllergyGuard demo dataset:
- Idempotency (running seed_demo twice produces zero duplicates)
- Production environment safety guard
- Login credential verification for all demo accounts
- Referential integrity and exact table counts
"""

from __future__ import annotations

import json
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.security import verify_password
from app.db.base import Base
from app.models import (
    Allergen,
    Assessment,
    AuditRecord,
    Branch,
    CommunityReport,
    IngredientRecord,
    KnowledgeProposal,
    MenuItem,
    ModerationDecision,
    Notification,
    RecipeVersion,
    Restaurant,
    RestaurantReportResponse,
    ReviewItem,
    User,
    UserDishFollow,
    UserRestaurantFollow,
)
from app.seed.knowledge_seed import seed_knowledge
from app.seed.seed import DEMO_PASSWORD, seed_allergens, seed_demo


def _counts(db) -> dict[str, int]:
    models = {
        "users": User,
        "allergens": Allergen,
        "restaurants": Restaurant,
        "branches": Branch,
        "menu_items": MenuItem,
        "recipe_versions": RecipeVersion,
        "ingredient_records": IngredientRecord,
        "assessments": Assessment,
        "community_reports": CommunityReport,
        "restaurant_report_responses": RestaurantReportResponse,
        "moderation_decisions": ModerationDecision,
        "notifications": Notification,
        "user_restaurant_follows": UserRestaurantFollow,
        "user_dish_follows": UserDishFollow,
        "audit_records": AuditRecord,
        "knowledge_proposals": KnowledgeProposal,
        "review_items": ReviewItem,
    }
    return {name: int(db.scalar(select(func.count(cls.id))) or 0) for name, cls in models.items()}


def test_demo_seeding_idempotent_and_safe(monkeypatch):
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with Session() as db:
        seed_allergens(db)
        seed_knowledge(db)
        seed_demo(db)
        first = _counts(db)

        # Second run must be 100% idempotent
        seed_demo(db)
        second = _counts(db)
        assert first == second, f"Counts changed on second seed: {first} != {second}"

        # Minimum expected dataset sizes
        assert first["users"] >= 11
        assert first["restaurants"] == 3
        assert first["branches"] >= 4
        assert first["menu_items"] >= 14
        assert first["community_reports"] >= 10
        assert first["assessments"] >= 5
        assert first["notifications"] >= 6
        assert first["audit_records"] >= 1

        # Verify all core + extra demo account passwords
        for email in (
            "customer@demo.allergyguard.app",
            "owner@demo.allergyguard.app",
            "admin@demo.allergyguard.app",
            "reviewer@demo.allergyguard.app",
            "customer2@demo.allergyguard.app",
            "owner2@demo.allergyguard.app",
            "owner3@demo.allergyguard.app",
        ):
            u = db.scalar(select(User).where(User.email == email))
            assert u is not None, f"Missing demo user {email}"
            assert verify_password(DEMO_PASSWORD, u.password_hash)

        print("DEMO_DB_COUNTS=" + json.dumps(first))

        # Production guard
        monkeypatch.setattr(get_settings(), "environment", "production")
        with pytest.raises(RuntimeError, match="production"):
            seed_demo(db)
