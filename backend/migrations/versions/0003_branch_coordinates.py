"""Branch coordinates, so customers can tell same-named restaurants apart by distance.

Revision ID: 0003
Revises: 0002
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # IF NOT EXISTS: also applies to a database adopted from before Alembic, which may already have them.
    op.execute("ALTER TABLE branches ADD COLUMN IF NOT EXISTS latitude DOUBLE PRECISION")
    op.execute("ALTER TABLE branches ADD COLUMN IF NOT EXISTS longitude DOUBLE PRECISION")


def downgrade() -> None:
    op.execute("ALTER TABLE branches DROP COLUMN IF EXISTS longitude")
    op.execute("ALTER TABLE branches DROP COLUMN IF EXISTS latitude")
