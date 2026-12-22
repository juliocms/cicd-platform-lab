"""Contract: remove the old title column after all readers have moved to name.

Revision ID: 0003_contract_item_title
Revises: 0002_expand_item_name
"""

import sqlalchemy as sa

from alembic import op

revision = "0003_contract_item_title"
down_revision = "0002_expand_item_name"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_items_legacy_title", table_name="items")
    op.drop_column("items", "legacy_title")


def downgrade() -> None:
    op.add_column(
        "items",
        sa.Column("legacy_title", sa.String(length=200), nullable=True),
    )
    op.execute("UPDATE items SET legacy_title = name")
    op.alter_column("items", "legacy_title", nullable=False)
    op.create_index("ix_items_legacy_title", "items", ["legacy_title"])
