"""Create moderation request and response tables.

Revision ID: 1
Revises:
Create Date: 2026-12-07
"""

from alembic import op
import sqlalchemy as sa


revision = "1"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "moderation_request",
        sa.Column("uuid", sa.CHAR(length=32), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("uuid"),
    )
    op.create_table(
        "moderation_response",
        sa.Column("uuid", sa.CHAR(length=32), nullable=False),
        sa.Column("decision", sa.String(length=5), nullable=False),
        sa.Column("categories", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("request", sa.CHAR(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["request"],
            ["moderation_request.uuid"],
            name="fk_moderation_response_moderation_request_uuid_request",
        ),
        sa.PrimaryKeyConstraint("uuid"),
        sa.UniqueConstraint("request"),
    )


def downgrade() -> None:
    op.drop_table("moderation_response")
    op.drop_table("moderation_request")
