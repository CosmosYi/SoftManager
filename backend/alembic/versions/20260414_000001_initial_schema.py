"""initial schema

Revision ID: 20260414_000001
Revises:
Create Date: 2026-04-14 22:40:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260414_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        sa.Column("department_id", sa.Integer(), nullable=False),
        sa.Column("roles", sa.String(length=255), nullable=False, server_default="student"),
        sa.Column("real_name", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("user_type", sa.String(length=32), nullable=False, server_default="STUDENT"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ENABLED"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "study_rooms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("campus", sa.String(length=64), nullable=False),
        sa.Column("building", sa.String(length=64), nullable=False),
        sa.Column("room_no", sa.String(length=64), nullable=False),
        sa.Column("open_scope", sa.String(length=32), nullable=False, server_default="ALL"),
        sa.Column("owner_department_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ENABLED"),
    )

    op.create_table(
        "seats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("study_rooms.id"), nullable=False),
        sa.Column("seat_no", sa.String(length=64), nullable=False),
        sa.Column("near_power", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("near_window", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ENABLED"),
    )

    op.create_table(
        "opening_rules",
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("study_rooms.id"), primary_key=True),
        sa.Column("open_start", sa.Time(), nullable=False),
        sa.Column("open_end", sa.Time(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ENABLED"),
    )

    op.create_table(
        "reservations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("seat_id", sa.Integer(), sa.ForeignKey("seats.id"), nullable=False),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("study_rooms.id"), nullable=False),
        sa.Column("start_at", sa.DateTime(), nullable=False),
        sa.Column("end_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING_SIGN_IN"),
    )

    op.create_table(
        "reservation_slots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("reservation_id", sa.Integer(), sa.ForeignKey("reservations.id"), nullable=False),
        sa.Column("seat_id", sa.Integer(), sa.ForeignKey("seats.id"), nullable=False),
        sa.Column("slot_start", sa.DateTime(), nullable=False),
        sa.Column("slot_end", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("seat_id", "slot_start", name="uq_reservation_slot_seat_start"),
    )

    op.create_table(
        "room_sign_codes",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("study_rooms.id"), nullable=False),
        sa.Column("sign_date", sa.Date(), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
    )

    op.create_table(
        "violation_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reservation_id", sa.Integer(), sa.ForeignKey("reservations.id"), nullable=False),
        sa.Column("violation_type", sa.String(length=32), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("receiver_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reservation_id", sa.Integer(), sa.ForeignKey("reservations.id"), nullable=False),
        sa.Column("type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=128), nullable=False),
        sa.Column("content", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column("detail", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "sessions",
        sa.Column("token", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "role_permissions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("role", sa.String(length=64), nullable=False),
        sa.Column("permission", sa.String(length=128), nullable=False),
    )
    op.create_index("ix_role_permissions_role", "role_permissions", ["role"], unique=False)

    op.create_table(
        "system_parameters",
        sa.Column("key", sa.String(length=128), primary_key=True),
        sa.Column("value", sa.String(length=255), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("system_parameters")
    op.drop_index("ix_role_permissions_role", table_name="role_permissions")
    op.drop_table("role_permissions")
    op.drop_table("audit_logs")
    op.drop_table("sessions")
    op.drop_table("notifications")
    op.drop_table("violation_records")
    op.drop_table("room_sign_codes")
    op.drop_table("reservation_slots")
    op.drop_table("reservations")
    op.drop_table("opening_rules")
    op.drop_table("seats")
    op.drop_table("study_rooms")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
