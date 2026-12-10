"""Add EXPIRED status and visibility_duration_days to notices.

Revision ID: 0002_notice_expiry_duration
Revises: 0001_initial_schema
Create Date: 2026-12-10
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_notice_expiry_duration"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add EXPIRED value to notice_status_enum safely outside transaction block
    with op.get_context().autocommit_block():
        op.execute("ALTER TYPE notice_status_enum ADD VALUE IF NOT EXISTS 'EXPIRED'")

    op.add_column(
        "notices",
        sa.Column("visibility_duration_days", sa.Integer(), nullable=True),
    )

    # Preserve existing notices intact; only mark notices already past expires_at as EXPIRED
    op.execute(
        """
        UPDATE notices
        SET status = 'EXPIRED'
        WHERE status = 'PUBLISHED'
          AND expires_at IS NOT NULL
          AND expires_at <= NOW()
        """
    )


def downgrade() -> None:
    # Revert any EXPIRED notices back to PUBLISHED before dropping column
    op.execute(
        """
        UPDATE notices
        SET status = 'PUBLISHED'
        WHERE status = 'EXPIRED'
        """
    )
    op.drop_column("notices", "visibility_duration_days")
    # Note: PostgreSQL does not support removing an enum value directly without recreating the type.
