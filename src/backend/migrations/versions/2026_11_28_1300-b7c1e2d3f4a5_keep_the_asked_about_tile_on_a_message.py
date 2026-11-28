"""keep the asked-about tile on a message

Revision ID: b7c1e2d3f4a5
Revises: 4906a4a20e0d
Create Date: 2026-11-28 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b7c1e2d3f4a5"
down_revision: str | Sequence[str] | None = "4906a4a20e0d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "messages", sa.Column("tile", postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("messages", "tile")
