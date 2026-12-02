"""Role separation (reviewer vs admin), reviewer workflow fields, and community knowledge sharing tables.

Revision ID: 0007
Revises: 0006
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: Union[str, Sequence[str], None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_column_if_missing(table: str, col: sa.Column) -> None:
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
    if col.name not in existing:
        op.add_column(table, col)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'reviewer'")
        op.execute("ALTER TYPE proposal_status ADD VALUE IF NOT EXISTS 'reviewed'")

    _add_column_if_missing("knowledge_proposals", sa.Column("reviewer_recommendation", sa.String(length=30), nullable=False, server_default=""))
    _add_column_if_missing("knowledge_proposals", sa.Column("reviewer_notes", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("knowledge_proposals", sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    _add_column_if_missing("knowledge_proposals", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))

    _add_column_if_missing("community_reports", sa.Column("reviewer_recommendation", sa.String(length=30), nullable=False, server_default=""))
    _add_column_if_missing("community_reports", sa.Column("reviewer_notes", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("community_reports", sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    _add_column_if_missing("community_reports", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "community_contributions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contributor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("anonymous_display", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("display_alias", sa.String(length=80), nullable=False, server_default="Community member"),
        sa.Column("source_kind", sa.String(length=30), nullable=False),
        sa.Column("normalized_concept", sa.String(length=200), nullable=False),
        sa.Column("ingredient_name", sa.String(length=200), nullable=False),
        sa.Column("detected_allergen", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("product_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("brand", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("product_variant", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("restaurant_id", sa.Integer(), sa.ForeignKey("restaurants.id", ondelete="SET NULL"), nullable=True),
        sa.Column("branch_id", sa.Integer(), sa.ForeignKey("branches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("dish_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("evidence_source", sa.String(length=50), nullable=False, server_default="manual"),
        sa.Column("observation_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("label_details", sa.Text(), nullable=False, server_default=""),
        sa.Column("user_confirmed_accuracy", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("consent_to_share", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="SUBMITTED"),
        sa.Column("confirmation_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dispute_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reviewer_recommendation", sa.String(length=30), nullable=False, server_default=""),
        sa.Column("reviewer_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("admin_decision_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("decided_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True,
    )
    op.create_index("ix_ccontrib_concept_status", "community_contributions", ["normalized_concept", "status"], if_not_exists=True)
    op.create_index("ix_ccontrib_brand_variant", "community_contributions", ["brand", "product_variant"], if_not_exists=True)

    op.create_table(
        "community_confirmations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contribution_id", sa.Integer(), sa.ForeignKey("community_contributions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("contribution_id", "user_id", "kind"),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table("community_confirmations")
    op.drop_table("community_contributions")
    for col in ("reviewed_at", "reviewed_by_id", "reviewer_notes", "reviewer_recommendation"):
        op.drop_column("community_reports", col)
        op.drop_column("knowledge_proposals", col)
