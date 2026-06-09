from __future__ import annotations


class LockKeys:
    @staticmethod
    def reservation_create(seat_id: int, date: str, start_time: str) -> str:
        return f"reservation:create:{seat_id}:{date}:{start_time}"

    @staticmethod
    def seat_operation(seat_id: int) -> str:
        return f"seat:operation:{seat_id}"

    @staticmethod
    def user_operation(user_id: int) -> str:
        return f"user:operation:{user_id}"

    @staticmethod
    def room_operation(room_id: int) -> str:
        return f"room:operation:{room_id}"


__all__ = ["LockKeys"]
