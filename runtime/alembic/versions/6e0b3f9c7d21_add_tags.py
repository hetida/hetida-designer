"""add tags to transformation revisions

Revision ID: 6e0b3f9c7d21
Revises: 2a99b886851b
Create Date: 2026-12-22

Existing transformation revisions get no tags. In particular the base components and
workflows only get their tag "base" when they are deployed again, e.g. at backend start.
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "6e0b3f9c7d21"
down_revision = "2a99b886851b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "transformation_revisions",
        sa.Column("tags", sa.JSON(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("transformation_revisions", "tags")
