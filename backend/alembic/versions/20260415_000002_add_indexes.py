"""性能优化 - 数据库索引和查询优化"""
from alembic import op
import sqlalchemy as sa


revision = "20260415_000002"
down_revision = "20260414_000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加性能优化索引"""

    # 预约表索引
    op.create_index("ix_reservations_student_id", "reservations", ["student_id"])
    op.create_index("ix_reservations_seat_id", "reservations", ["seat_id"])
    op.create_index("ix_reservations_status", "reservations", ["status"])
    op.create_index("ix_reservations_start_at", "reservations", ["start_at"])
    op.create_index("ix_reservations_student_status", "reservations", ["student_id", "status"])

    # 座位表索引
    op.create_index("ix_seats_room_id", "seats", ["room_id"])
    op.create_index("ix_seats_status", "seats", ["status"])
    op.create_index("ix_seats_room_status", "seats", ["room_id", "status"])

    # 预约时间段表索引
    op.create_index("ix_reservation_slots_seat_id", "reservation_slots", ["seat_id"])
    op.create_index("ix_reservation_slots_slot_start", "reservation_slots", ["slot_start"])

    # 违约记录表索引
    op.create_index("ix_violation_records_student_id", "violation_records", ["student_id"])
    op.create_index("ix_violation_records_occurred_at", "violation_records", ["occurred_at"])

    # 通知表索引
    op.create_index("ix_notifications_receiver_id", "notifications", ["receiver_id"])
    op.create_index("ix_notifications_type", "notifications", ["type"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])

    # Session 表索引
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_expires_at", "sessions", ["expires_at"])


def downgrade() -> None:
    """移除索引"""
    op.drop_index("ix_sessions_expires_at", table_name="sessions")
    op.drop_index("ix_sessions_user_id", table_name="sessions")
    op.drop_index("ix_notifications_created_at", table_name="notifications")
    op.drop_index("ix_notifications_type", table_name="notifications")
    op.drop_index("ix_notifications_receiver_id", table_name="notifications")
    op.drop_index("ix_violation_records_occurred_at", table_name="violation_records")
    op.drop_index("ix_violation_records_student_id", table_name="violation_records")
    op.drop_index("ix_reservation_slots_slot_start", table_name="reservation_slots")
    op.drop_index("ix_reservation_slots_seat_id", table_name="reservation_slots")
    op.drop_index("ix_seats_room_status", table_name="seats")
    op.drop_index("ix_seats_status", table_name="seats")
    op.drop_index("ix_seats_room_id", table_name="seats")
    op.drop_index("ix_reservations_student_status", table_name="reservations")
    op.drop_index("ix_reservations_start_at", table_name="reservations")
    op.drop_index("ix_reservations_status", table_name="reservations")
    op.drop_index("ix_reservations_seat_id", table_name="reservations")
    op.drop_index("ix_reservations_student_id", table_name="reservations")
