"""AllergyGuard 3.0 tables: Indian ingredient dictionary, regional dishes, product comparisons,
label learning progress, allergy passports + share tokens, community corrections, awareness cards.

Revision ID: 0004
Revises: 0003
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "indian_ingredients",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=False),
        sa.Column("name_mr", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("name_hi", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("alternate_names", sa.JSON(), nullable=False),
        sa.Column("scientific_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("description_en", sa.Text(), nullable=False, server_default=""),
        sa.Column("description_mr", sa.Text(), nullable=False, server_default=""),
        sa.Column("description_hi", sa.Text(), nullable=False, server_default=""),
        sa.Column("culinary_uses", sa.JSON(), nullable=False),
        sa.Column("regional_usage", sa.JSON(), nullable=False),
        sa.Column("typical_composition", sa.JSON(), nullable=False),
        sa.Column("allergen_links", sa.JSON(), nullable=False),
        sa.Column("hidden_label_names", sa.JSON(), nullable=False),
        sa.Column("cross_contact_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("sources", sa.JSON(), nullable=False),
        sa.Column("verification_status", sa.String(length=30), nullable=False, server_default="unverified"),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("concept_slug", sa.String(length=80), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_indian_ingredients_slug", "indian_ingredients", ["slug"], unique=True, if_not_exists=True)
    op.create_index("ix_indian_ingredients_name_en", "indian_ingredients", ["name_en"], if_not_exists=True)
    op.create_index("ix_indian_ingredients_category", "indian_ingredients", ["category"], if_not_exists=True)
    op.create_index("ix_indian_ingredients_verification_status", "indian_ingredients", ["verification_status"], if_not_exists=True)

    op.create_table(
        "indian_dishes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=False),
        sa.Column("name_mr", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("name_hi", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("region", sa.String(length=80), nullable=False),
        sa.Column("cuisine", sa.String(length=80), nullable=False),
        sa.Column("description_en", sa.Text(), nullable=False, server_default=""),
        sa.Column("description_mr", sa.Text(), nullable=False, server_default=""),
        sa.Column("description_hi", sa.Text(), nullable=False, server_default=""),
        sa.Column("ingredients_breakdown", sa.JSON(), nullable=False),
        sa.Column("variations", sa.JSON(), nullable=False),
        sa.Column("potential_allergens", sa.JSON(), nullable=False),
        sa.Column("hidden_allergen_notes", sa.JSON(), nullable=False),
        sa.Column("preparation_questions", sa.JSON(), nullable=False),
        sa.Column("sources", sa.JSON(), nullable=False),
        sa.Column("verification_status", sa.String(length=30), nullable=False, server_default="unverified"),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_indian_dishes_slug", "indian_dishes", ["slug"], unique=True, if_not_exists=True)
    op.create_index("ix_indian_dishes_name_en", "indian_dishes", ["name_en"], if_not_exists=True)
    op.create_index("ix_indian_dishes_region", "indian_dishes", ["region"], if_not_exists=True)
    op.create_index("ix_indian_dishes_cuisine", "indian_dishes", ["cuisine"], if_not_exists=True)
    op.create_index("ix_indian_dishes_verification_status", "indian_dishes", ["verification_status"], if_not_exists=True)

    op.create_table(
        "product_comparisons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_product_comparisons_user_id", "product_comparisons", ["user_id"], if_not_exists=True)
    op.create_index("ix_product_comparisons_created_at", "product_comparisons", ["created_at"], if_not_exists=True)

    op.create_table(
        "learning_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("module_slug", sa.String(length=80), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("answers", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "module_slug"),
        if_not_exists=True
    )
    op.create_index("ix_learning_progress_user_id", "learning_progress", ["user_id"], if_not_exists=True)
    op.create_index("ix_learning_progress_module_slug", "learning_progress", ["module_slug"], if_not_exists=True)

    op.create_table(
        "allergy_passports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("preferred_language", sa.String(length=10), nullable=False, server_default="en"),
        sa.Column("custom_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("emergency_contact", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("consent_given", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_allergy_passports_user_id", "allergy_passports", ["user_id"], unique=True, if_not_exists=True)

    op.create_table(
        "passport_share_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("passport_id", sa.Integer(), sa.ForeignKey("allergy_passports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("access_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_passport_share_tokens_passport_id", "passport_share_tokens", ["passport_id"], if_not_exists=True)
    op.create_index("ix_passport_share_tokens_token_hash", "passport_share_tokens", ["token_hash"], unique=True, if_not_exists=True)

    op.create_table(
        "community_corrections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("target_type", sa.String(length=40), nullable=False),
        sa.Column("target_slug", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("correction_kind", sa.String(length=60), nullable=False),
        sa.Column("proposed_value", sa.JSON(), nullable=False),
        sa.Column("existing_value", sa.JSON(), nullable=False),
        sa.Column("evidence_url", sa.Text(), nullable=False, server_default=""),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewer_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_community_corrections_user_id", "community_corrections", ["user_id"], if_not_exists=True)
    op.create_index("ix_community_corrections_target_type", "community_corrections", ["target_type"], if_not_exists=True)
    op.create_index("ix_community_corrections_target_slug", "community_corrections", ["target_slug"], if_not_exists=True)
    op.create_index("ix_community_corrections_status", "community_corrections", ["status"], if_not_exists=True)

    op.create_table(
        "allergen_awareness_cards",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("allergen_code", sa.String(length=50), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_mr", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("name_hi", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("alternative_names", sa.JSON(), nullable=False),
        sa.Column("indian_food_examples", sa.JSON(), nullable=False),
        sa.Column("packaged_examples", sa.JSON(), nullable=False),
        sa.Column("label_terminology", sa.JSON(), nullable=False),
        sa.Column("hidden_sources", sa.JSON(), nullable=False),
        sa.Column("sources", sa.JSON(), nullable=False),
        sa.Column("verification_status", sa.String(length=30), nullable=False, server_default="unverified"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_allergen_awareness_cards_allergen_code", "allergen_awareness_cards", ["allergen_code"], unique=True, if_not_exists=True)


def downgrade() -> None:
    op.drop_table("allergen_awareness_cards")
    op.drop_table("community_corrections")
    op.drop_table("passport_share_tokens")
    op.drop_table("allergy_passports")
    op.drop_table("learning_progress")
    op.drop_table("product_comparisons")
    op.drop_table("indian_dishes")
    op.drop_table("indian_ingredients")
