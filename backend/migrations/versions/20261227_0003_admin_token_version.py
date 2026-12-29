"""Add token_version column to admins for multi-device JWT invalidation.

Revision ID: 0003_admin_token_version
Revises: 0002_notice_expiry_duration
Create Date: 2026-12-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_admin_token_version"
down_revision: Union[str, None] = "0002_notice_expiry_duration"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "admins",
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_column("admins", "token_version")
