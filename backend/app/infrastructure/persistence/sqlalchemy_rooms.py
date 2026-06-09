from __future__ import annotations

from datetime import time

from sqlalchemy import select

from app.domain import OpeningRule, Seat, StudyRoom
from app.infrastructure.persistence.sqlalchemy_mappers import to_opening_rule, to_room, to_seat
from app.infrastructure.persistence.sqlalchemy_models import OpeningRuleModel, SeatModel, StudyRoomModel


class SQLAlchemyRoomSeatOperations:
    def get_room(self, room_id: int) -> StudyRoom | None:
        with self._session() as session:
            model = session.get(StudyRoomModel, room_id)
            return to_room(model) if model else None

    def list_rooms(self) -> list[StudyRoom]:
        with self._session() as session:
            return [to_room(model) for model in session.scalars(select(StudyRoomModel)).all()]

    def create_room(self, room: StudyRoom) -> StudyRoom:
        with self._session() as session:
            model = StudyRoomModel(
                name=room.name,
                campus=room.campus,
                building=room.building,
                room_no=room.room_no,
                open_scope=room.open_scope,
                owner_department_id=room.owner_department_id,
                status=room.status,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            session.add(OpeningRuleModel(room_id=model.id, open_start=time(7, 0), open_end=time(22, 0)))
            session.commit()
            return to_room(model)

    def update_room(self, room_id: int, room: StudyRoom) -> StudyRoom | None:
        with self._session() as session:
            model = session.get(StudyRoomModel, room_id)
            if model is None:
                return None
            model.name = room.name
            model.campus = room.campus
            model.building = room.building
            model.room_no = room.room_no
            model.open_scope = room.open_scope
            model.owner_department_id = room.owner_department_id
            model.status = room.status
            session.commit()
            return to_room(model)

    def update_room_status(self, room_id: int, status: str) -> StudyRoom | None:
        with self._session() as session:
            model = session.get(StudyRoomModel, room_id)
            if model is None:
                return None
            model.status = status
            session.commit()
            return to_room(model)

    def update_opening_rule(self, room_id: int, rule: OpeningRule) -> OpeningRule | None:
        with self._session() as session:
            model = session.get(OpeningRuleModel, room_id)
            if model is None:
                return None
            model.open_start = rule.open_start
            model.open_end = rule.open_end
            model.status = rule.status
            session.commit()
            return to_opening_rule(model)

    def get_seat(self, seat_id: int) -> Seat | None:
        with self._session() as session:
            model = session.get(SeatModel, seat_id)
            return to_seat(model) if model else None

    def list_seats(self) -> list[Seat]:
        with self._session() as session:
            return [to_seat(model) for model in session.scalars(select(SeatModel)).all()]

    def list_seats_by_room(self, room_id: int | None = None) -> list[Seat]:
        with self._session() as session:
            stmt = select(SeatModel)
            if room_id is not None:
                stmt = stmt.where(SeatModel.room_id == room_id)
            return [to_seat(model) for model in session.scalars(stmt).all()]

    def create_seat(self, seat: Seat) -> Seat:
        with self._session() as session:
            model = SeatModel(
                room_id=seat.room_id,
                seat_no=seat.seat_no,
                near_power=seat.near_power,
                near_window=seat.near_window,
                status=seat.status,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_seat(model)

    def update_seat(self, seat_id: int, seat: Seat) -> Seat | None:
        with self._session() as session:
            model = session.get(SeatModel, seat_id)
            if model is None:
                return None
            model.room_id = seat.room_id
            model.seat_no = seat.seat_no
            model.near_power = seat.near_power
            model.near_window = seat.near_window
            model.status = seat.status
            session.commit()
            return to_seat(model)

    def update_seat_status(self, seat_id: int, status: str) -> Seat | None:
        with self._session() as session:
            model = session.get(SeatModel, seat_id)
            if model is None:
                return None
            model.status = status
            session.commit()
            return to_seat(model)

    def get_opening_rule(self, room_id: int) -> OpeningRule | None:
        with self._session() as session:
            model = session.get(OpeningRuleModel, room_id)
            return to_opening_rule(model) if model else None

    def list_opening_rules(self) -> list[OpeningRule]:
        with self._session() as session:
            return [to_opening_rule(model) for model in session.scalars(select(OpeningRuleModel)).all()]
