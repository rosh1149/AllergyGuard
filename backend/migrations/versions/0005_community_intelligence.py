"""AllergyGuard Community Intelligence tables and audit/recipe enrichments.

Revision ID: 0005
Revises: 0004
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_column_if_missing(table: str, col: sa.Column) -> None:
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
    if col.name not in existing:
        op.add_column(table, col)


def upgrade() -> None:
    # Enrich existing recipe_versions, ingredient_records, and audit_records
    _add_column_if_missing("recipe_versions", sa.Column("preparation_notes", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("recipe_versions", sa.Column("supplier_info", sa.String(length=200), nullable=False, server_default=""))
    _add_column_if_missing("recipe_versions", sa.Column("declaration_source", sa.String(length=100), nullable=False, server_default="restaurant"))
    _add_column_if_missing("ingredient_records", sa.Column("quantity_label", sa.String(length=80), nullable=False, server_default=""))

    _add_column_if_missing("audit_records", sa.Column("user_role", sa.String(length=30), nullable=False, server_default=""))
    _add_column_if_missing("audit_records", sa.Column("previous_value", sa.JSON(), nullable=True))
    _add_column_if_missing("audit_records", sa.Column("new_value", sa.JSON(), nullable=True))
    _add_column_if_missing("audit_records", sa.Column("reason", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("audit_records", sa.Column("approval_status", sa.String(length=40), nullable=False, server_default=""))
    _add_column_if_missing("audit_records", sa.Column("related_event_id", sa.String(length=64), nullable=False, server_default=""))

    op.create_table(
        "community_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("restaurant_id", sa.Integer(), sa.ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("branch_id", sa.Integer(), sa.ForeignKey("branches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("menu_item_id", sa.Integer(), sa.ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recipe_version_id", sa.Integer(), sa.ForeignKey("recipe_versions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="SUBMITTED"),
        sa.Column("visit_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("order_details", sa.Text(), nullable=False, server_default=""),
        sa.Column("relevant_allergens", sa.JSON(), nullable=False),
        sa.Column("disclosed_ingredients", sa.Text(), nullable=False, server_default=""),
        sa.Column("cross_contact_discussed", sa.Boolean(), nullable=True),
        sa.Column("experience_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("written_feedback", sa.Text(), nullable=False, server_default=""),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("evidence_filename", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("evidence_mime", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("evidence_size", sa.Integer(), nullable=True),
        sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("share_allergen_context", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("consent_accepted", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_flagged", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("flag_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("submission_hash", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("proposed_ingredients", sa.JSON(), nullable=True),
        sa.Column("proposed_allergens", sa.JSON(), nullable=True),
        sa.Column("proposed_cross_contact", sa.JSON(), nullable=True),
        sa.Column("proposed_change_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_community_reports_rest_status", "community_reports", ["restaurant_id", "status"], if_not_exists=True)
    op.create_index("ix_community_reports_item_created", "community_reports", ["menu_item_id", "created_at"], if_not_exists=True)
    op.create_index("ix_community_reports_submission_hash", "community_reports", ["submission_hash"], if_not_exists=True)

    op.create_table(
        "restaurant_report_responses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("community_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("restaurant_id", sa.Integer(), sa.ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("responder_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action_type", sa.String(length=40), nullable=False),
        sa.Column("response_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("proposed_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_restaurant_report_responses_report_id", "restaurant_report_responses", ["report_id"], if_not_exists=True)

    op.create_table(
        "moderation_decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("community_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("admin_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("decision", sa.String(length=40), nullable=False),
        sa.Column("previous_status", sa.String(length=40), nullable=False),
        sa.Column("new_status", sa.String(length=40), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("applied_recipe_version_id", sa.Integer(), sa.ForeignKey("recipe_versions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_moderation_decisions_report_id", "moderation_decisions", ["report_id"], if_not_exists=True)

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False, server_default=""),
        sa.Column("link_url", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("entity_type", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_notifications_user_unread", "notifications", ["user_id", "is_read", "created_at"], if_not_exists=True)

    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("in_app_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("menu_updates_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("report_updates_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("moderation_alerts_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("followed_only", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )

    op.create_table(
        "user_restaurant_follows",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("restaurant_id", sa.Integer(), sa.ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_favorite", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "restaurant_id"),
        if_not_exists=True
    )

    op.create_table(
        "user_dish_follows",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("menu_item_id", sa.Integer(), sa.ForeignKey("menu_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "menu_item_id"),
        if_not_exists=True
    )

    op.create_table(
        "domain_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(length=64), nullable=False, unique=True),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("restaurant_id", sa.Integer(), nullable=True),
        sa.Column("menu_item_id", sa.Integer(), nullable=True),
        sa.Column("report_id", sa.Integer(), nullable=True),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("actor_role", sa.String(length=30), nullable=False, server_default=""),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        if_not_exists=True
    )
    op.create_index("ix_domain_events_event_type", "domain_events", ["event_type"], if_not_exists=True)
    op.create_index("ix_domain_events_restaurant_id", "domain_events", ["restaurant_id"], if_not_exists=True)


def downgrade() -> None:
    op.drop_table("domain_events")
    op.drop_table("user_dish_follows")
    op.drop_table("user_restaurant_follows")
    op.drop_table("notification_preferences")
    op.drop_table("notifications")
    op.drop_table("moderation_decisions")
    op.drop_table("restaurant_report_responses")
    op.drop_table("community_reports")
    for col in ("related_event_id", "approval_status", "reason", "new_value", "previous_value", "user_role"):
        op.drop_column("audit_records", col)
    op.drop_column("ingredient_records", "quantity_label")
    for col in ("declaration_source", "supplier_info", "preparation_notes"):
        op.drop_column("recipe_versions", col)
