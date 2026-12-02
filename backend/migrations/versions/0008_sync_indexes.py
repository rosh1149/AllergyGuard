"""Sync missing model indexes for community and ingredient_images tables.

Revision ID: 0008
Revises: 0007
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0008"
down_revision: Union[str, Sequence[str], None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEXES: list[tuple[str, str, str]] = [
    ("ix_community_reports_branch_id", "community_reports", "branch_id"),
    ("ix_community_reports_category", "community_reports", "category"),
    ("ix_community_reports_customer_id", "community_reports", "customer_id"),
    ("ix_community_reports_menu_item_id", "community_reports", "menu_item_id"),
    ("ix_community_reports_restaurant_id", "community_reports", "restaurant_id"),
    ("ix_community_reports_status", "community_reports", "status"),
    ("ix_domain_events_created_at", "domain_events", "created_at"),
    ("ix_domain_events_menu_item_id", "domain_events", "menu_item_id"),
    ("ix_domain_events_report_id", "domain_events", "report_id"),
    ("ix_ingredient_images_allergen_id", "ingredient_images", "allergen_id"),
    ("ix_ingredient_images_concept_id", "ingredient_images", "concept_id"),
    ("ix_ingredient_images_verification_status", "ingredient_images", "verification_status"),
    ("ix_moderation_decisions_created_at", "moderation_decisions", "created_at"),
    ("ix_notification_preferences_user_id", "notification_preferences", "user_id"),
    ("ix_notifications_created_at", "notifications", "created_at"),
    ("ix_notifications_event_type", "notifications", "event_type"),
    ("ix_notifications_is_read", "notifications", "is_read"),
    ("ix_notifications_user_id", "notifications", "user_id"),
    ("ix_restaurant_report_responses_created_at", "restaurant_report_responses", "created_at"),
    ("ix_restaurant_report_responses_restaurant_id", "restaurant_report_responses", "restaurant_id"),
    ("ix_user_dish_follows_menu_item_id", "user_dish_follows", "menu_item_id"),
    ("ix_user_dish_follows_user_id", "user_dish_follows", "user_id"),
    ("ix_user_restaurant_follows_restaurant_id", "user_restaurant_follows", "restaurant_id"),
    ("ix_user_restaurant_follows_user_id", "user_restaurant_follows", "user_id"),
    ("ix_community_contributions_contributor_id", "community_contributions", "contributor_id"),
    ("ix_community_contributions_normalized_concept", "community_contributions", "normalized_concept"),
    ("ix_community_contributions_detected_allergen", "community_contributions", "detected_allergen"),
    ("ix_community_contributions_brand", "community_contributions", "brand"),
    ("ix_community_contributions_restaurant_id", "community_contributions", "restaurant_id"),
    ("ix_community_contributions_branch_id", "community_contributions", "branch_id"),
    ("ix_community_contributions_status", "community_contributions", "status"),
    ("ix_community_confirmations_contribution_id", "community_confirmations", "contribution_id"),
    ("ix_community_confirmations_user_id", "community_confirmations", "user_id"),
]


def upgrade() -> None:
    for idx_name, table_name, col_name in _INDEXES:
        op.create_index(idx_name, table_name, [col_name], unique=False, if_not_exists=True)


def downgrade() -> None:
    for idx_name, table_name, _ in reversed(_INDEXES):
        op.drop_index(idx_name, table_name=table_name, if_exists=True)
