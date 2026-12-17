"""Initial schema for users, cameras, detection_records, and threshold_alerts.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=64), nullable=False, unique=True),
        sa.Column("email", sa.String(length=255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("viewer", "operator", "admin", name="user_role_enum"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "cameras",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("camera_key", sa.String(length=64), nullable=False, unique=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("stream_url", sa.String(length=512), nullable=False),
        sa.Column("location", sa.String(length=128), nullable=False),
        sa.Column("angle", sa.String(length=32), nullable=False),
        sa.Column("line_x1", sa.Float(), nullable=False),
        sa.Column("line_y1", sa.Float(), nullable=False),
        sa.Column("line_x2", sa.Float(), nullable=False),
        sa.Column("line_y2", sa.Float(), nullable=False),
        sa.Column("alert_threshold_per_hour", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "authorization_confirmed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "detection_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "camera_key",
            sa.String(length=64),
            sa.ForeignKey("cameras.camera_key", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_filename", sa.String(length=255), nullable=True),
        sa.Column("vehicle_class", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("track_id", sa.Integer(), nullable=True),
        sa.Column(
            "counted_crossing", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("bbox_json", sa.Text(), nullable=False),
        sa.Column("plate_text", sa.String(length=32), nullable=True),
        sa.Column("plate_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "threshold_alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("camera_key", sa.String(length=64), nullable=False),
        sa.Column("hour_bucket", sa.String(length=32), nullable=False),
        sa.Column("vehicle_count", sa.Integer(), nullable=False),
        sa.Column("threshold", sa.Integer(), nullable=False),
        sa.Column(
            "acknowledged", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("threshold_alerts")
    op.drop_table("detection_records")
    op.drop_table("cameras")
    op.drop_table("users")
