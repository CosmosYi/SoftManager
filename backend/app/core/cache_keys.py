from __future__ import annotations


class CacheKeys:
    @staticmethod
    def room(room_id: int) -> str:
        return f"room:{room_id}"

    @staticmethod
    def rooms_list() -> str:
        return "rooms:list"

    @staticmethod
    def seat(seat_id: int) -> str:
        return f"seat:{seat_id}"

    @staticmethod
    def seats_by_room(room_id: int) -> str:
        return f"seats:room:{room_id}"

    @staticmethod
    def available_seats(date: str, start_time: str, end_time: str) -> str:
        return f"seats:available:{date}:{start_time}:{end_time}"

    @staticmethod
    def user_permissions(user_id: int) -> str:
        return f"user:{user_id}:permissions"

    @staticmethod
    def system_parameters() -> str:
        return "system:parameters"


__all__ = ["CacheKeys"]
