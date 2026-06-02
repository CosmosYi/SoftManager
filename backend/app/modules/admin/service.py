from __future__ import annotations

from datetime import time

from app.domain import ENABLED, OpeningRule, Seat, StudyRoom
from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.modules.reservation.service import ReservationError


class AdminService:
    def __init__(self, repo: InMemoryRepository, cache=None) -> None:
        self.repo = repo
        self.cache = cache

    def list_rooms(self) -> list[StudyRoom]:
        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            cache_key = CacheKeys.rooms_list()
            cached = self.cache.get(cache_key)
            if cached:
                return [StudyRoom(**room) for room in cached]

        rooms = sorted(self.repo.list_rooms(), key=lambda room: room.id)

        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            cache_key = CacheKeys.rooms_list()
            self.cache.set(
                cache_key,
                [
                    {
                        "id": room.id,
                        "name": room.name,
                        "campus": room.campus,
                        "building": room.building,
                        "room_no": room.room_no,
                        "open_scope": room.open_scope,
                        "owner_department_id": room.owner_department_id,
                        "status": room.status,
                    }
                    for room in rooms
                ],
                ttl=300,
            )

        return rooms

    def create_room(
        self,
        name: str,
        campus: str,
        building: str,
        room_no: str,
        open_scope: str,
        owner_department_id: int | None = None,
        status: str = ENABLED,
        open_start: time | None = None,
        open_end: time | None = None,
    ) -> StudyRoom:
        room = StudyRoom(
            id=0,
            name=name,
            campus=campus,
            building=building,
            room_no=room_no,
            open_scope=open_scope,
            owner_department_id=owner_department_id,
            status=status,
        )
        created = self.repo.create_room(room)

        if open_start is not None and open_end is not None:
            rule = OpeningRule(room_id=created.id, open_start=open_start, open_end=open_end, status=ENABLED)
            self.repo.update_opening_rule(created.id, rule)

        if self.cache:
            self._invalidate_room_and_seat_cache()

        return created

    def update_room(
        self,
        room_id: int,
        name: str,
        campus: str,
        building: str,
        room_no: str,
        open_scope: str,
        owner_department_id: int | None = None,
        status: str = ENABLED,
        open_start: time | None = None,
        open_end: time | None = None,
    ) -> StudyRoom:
        updated = self.repo.update_room(
            room_id,
            StudyRoom(
                id=room_id,
                name=name,
                campus=campus,
                building=building,
                room_no=room_no,
                open_scope=open_scope,
                owner_department_id=owner_department_id,
                status=status,
            ),
        )
        if updated is None:
            raise ReservationError("自习室不存在", 404)

        if open_start is not None and open_end is not None:
            rule = OpeningRule(room_id=room_id, open_start=open_start, open_end=open_end, status=ENABLED)
            self.repo.update_opening_rule(room_id, rule)

        if self.cache:
            self._invalidate_room_and_seat_cache()
        return updated

    def update_room_status(self, room_id: int, status: str) -> StudyRoom:
        updated = self.repo.update_room_status(room_id, status)
        if updated is None:
            raise ReservationError("自习室不存在", 404)
        if self.cache:
            self._invalidate_room_and_seat_cache()
        return updated

    def list_seats(self, room_id: int | None = None) -> list[Seat]:
        return sorted(self.repo.list_seats_by_room(room_id), key=lambda seat: (seat.room_id, seat.seat_no))

    def list_opening_rules(self) -> list[dict[str, object]]:
        items: list[dict[str, object]] = []
        for room in self.list_rooms():
            rule = self.repo.get_opening_rule(room.id)
            if rule is None:
                continue
            items.append(
                {
                    "roomId": room.id,
                    "roomName": room.name,
                    "openStart": rule.open_start,
                    "openEnd": rule.open_end,
                    "status": rule.status,
                }
            )
        return items

    def update_opening_rule(self, room_id: int, open_start, open_end, status: str) -> dict[str, object]:
        self._validate_opening_range(open_start, open_end)
        room = self.repo.get_room(room_id)
        if room is None:
            raise ReservationError("自习室不存在", 404)
        rule = self.repo.update_opening_rule(
            room_id,
            OpeningRule(room_id=room_id, open_start=open_start, open_end=open_end, status=status),
        )
        if rule is None:
            raise ReservationError("开放规则不存在", 404)
        if self.cache:
            self._invalidate_room_and_seat_cache()
        return {
            "roomId": room.id,
            "roomName": room.name,
            "openStart": rule.open_start,
            "openEnd": rule.open_end,
            "status": rule.status,
        }

    def list_reservations(self) -> list:
        return self.repo.list_reservations()

    def list_reservations_page(self, limit: int, offset: int) -> tuple[list, int]:
        if hasattr(self.repo, "list_reservations_page") and hasattr(self.repo, "count_reservations"):
            return self.repo.list_reservations_page(limit=limit, offset=offset), self.repo.count_reservations()
        items = self.repo.list_reservations()
        return items[offset : offset + limit], len(items)

    def create_reservation_for_student(
        self,
        reservation_service,
        student_id: int,
        seat_id: int,
        start_at,
        end_at,
    ):
        return reservation_service.create_reservation(student_id, seat_id, start_at, end_at)

    def cancel_reservation_for_student(self, reservation_id: int):
        reservation = self.repo.get_reservation(reservation_id)
        if reservation is None:
            raise ReservationError("预约不存在", 404)
        if reservation.status not in ("PENDING_SIGN_IN", "SIGNED_IN"):
            raise ReservationError("当前预约状态不可取消", 400)
        cancelled = self.repo.cancel_reservation(reservation_id, "CANCELLED_BY_ADMIN")
        if cancelled is None:
            raise ReservationError("预约不存在", 404)
        return cancelled

    def create_seat(self, room_id: int, seat_no: str, near_power: bool, near_window: bool, status: str = ENABLED) -> Seat:
        room = self.repo.get_room(room_id)
        if room is None:
            raise ReservationError("自习室不存在", 404)
        seat = Seat(
            id=0,
            room_id=room_id,
            seat_no=seat_no,
            near_power=near_power,
            near_window=near_window,
            status=status,
        )
        created = self.repo.create_seat(seat)
        if self.cache:
            self._invalidate_available_seat_cache()
        return created

    def update_seat(self, seat_id: int, room_id: int, seat_no: str, near_power: bool, near_window: bool, status: str = ENABLED) -> Seat:
        room = self.repo.get_room(room_id)
        if room is None:
            raise ReservationError("自习室不存在", 404)
        updated = self.repo.update_seat(
            seat_id,
            Seat(
                id=seat_id,
                room_id=room_id,
                seat_no=seat_no,
                near_power=near_power,
                near_window=near_window,
                status=status,
            ),
        )
        if updated is None:
            raise ReservationError("座位不存在", 404)
        if self.cache:
            self._invalidate_available_seat_cache()
        return updated

    def update_seat_status(self, seat_id: int, status: str) -> Seat:
        updated = self.repo.update_seat_status(seat_id, status)
        if updated is None:
            raise ReservationError("座位不存在", 404)
        if self.cache:
            self._invalidate_available_seat_cache()
        return updated

    def list_system_parameters(self) -> dict[str, str]:
        return self.repo.list_system_parameters()

    def update_system_parameter(self, key: str, value: str) -> dict[str, str]:
        updated_key, updated_value = self.repo.update_system_parameter(key, value)
        if self.cache:
            from app.infrastructure.cache.client import CacheKeys

            self.cache.delete(CacheKeys.system_parameters())
        return {"key": updated_key, "value": updated_value}

    def _invalidate_room_and_seat_cache(self) -> None:
        from app.infrastructure.cache.client import CacheKeys

        self.cache.delete(CacheKeys.rooms_list())
        self._invalidate_available_seat_cache()

    def _invalidate_available_seat_cache(self) -> None:
        self.cache.delete_pattern("seats:available:*")

    def _validate_opening_range(self, open_start, open_end) -> None:
        if open_start is None or open_end is None:
            return
        if open_start >= open_end:
            raise ReservationError("开放结束时间必须晚于开始时间")


__all__ = ["AdminService"]
