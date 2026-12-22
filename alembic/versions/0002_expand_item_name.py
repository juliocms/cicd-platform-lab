"""Expand: add name and backfill it before deploying dual-write code.

Revision ID: 0002_expand_item_name
Revises: 0001_create_items
"""

import sqlalchemy as sa

from alembic import op

revision = "0002_expand_item_name"
down_revision = "0001_create_items"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("items", sa.Column("name", sa.String(length=200), nullable=True))
    op.execute("UPDATE items SET name = legacy_title")
    op.alter_column("items", "name", nullable=False)
    op.create_index("ix_items_name", "items", ["name"])


def downgrade() -> None:
    op.drop_index("ix_items_name", table_name="items")
    op.drop_column("items", "name")
