"""Create items with the original title column.

Revision ID: 0001_create_items
Revises:
"""

import sqlalchemy as sa

from alembic import op

revision = "0001_create_items"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("legacy_title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
    )
    op.create_index("ix_items_legacy_title", "items", ["legacy_title"])


def downgrade() -> None:
    op.drop_index("ix_items_legacy_title", table_name="items")
    op.drop_table("items")
