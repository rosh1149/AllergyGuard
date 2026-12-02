"""Ingredient images table for cached, license-verified ingredient illustrations.

Revision ID: 0006
Revises: 0005
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ingredient_images",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("normalized_name", sa.String(length=200), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("concept_id", sa.Integer(), sa.ForeignKey("ingredient_concepts.id", ondelete="SET NULL"), nullable=True),
        sa.Column("allergen_id", sa.Integer(), sa.ForeignKey("allergens.id", ondelete="SET NULL"), nullable=True),
        sa.Column("provider", sa.String(length=50), nullable=False, server_default="fallback"),
        sa.Column("source_url", sa.Text(), nullable=False, server_default=""),
        sa.Column("source_page_url", sa.Text(), nullable=False, server_default=""),
        sa.Column("image_title", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("creator", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("license_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("license_url", sa.Text(), nullable=False, server_default=""),
        sa.Column("license_version", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("attribution", sa.Text(), nullable=False, server_default=""),
        sa.Column("storage_path", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("mime_type", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("width", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("height", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("image_type", sa.String(length=40), nullable=False, server_default="fallback_sticker"),
        sa.Column("fallback_category", sa.String(length=50), nullable=False, server_default="custom"),
        sa.Column("relevance_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("verification_status", sa.String(length=30), nullable=False, server_default="FALLBACK"),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_fallback", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("error_message", sa.Text(), nullable=False, server_default=""),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_ingredient_images_normalized_name", "ingredient_images", ["normalized_name"], if_not_exists=True)
    op.create_index("ix_ingredient_images_norm_primary", "ingredient_images", ["normalized_name", "is_primary"], if_not_exists=True)


def downgrade() -> None:
    op.drop_table("ingredient_images")
