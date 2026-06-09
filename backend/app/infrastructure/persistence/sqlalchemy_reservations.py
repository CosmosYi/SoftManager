from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.domain import Reservation, ReservationSlot
from app.infrastructure.persistence.sqlalchemy_mappers import to_reservation, to_sign_code, to_violation
from app.infrastructure.persistence.sqlalchemy_models import (
    ReservationModel,
    ReservationSlotModel,
    RoomSignCodeModel,
    ViolationRecordModel,
)


class SQLAlchemyReservationOperations:
    def has_reservation_overlap(self, seat_id: int, start_at, end_at) -> bool:
        with self._session() as session:
            return session.scalar(
                select(ReservationModel.id).where(
                    ReservationModel.seat_id == seat_id,
                    ReservationModel.status.in_(["PENDING_SIGN_IN", "SIGNED_IN"]),
                    start_at < ReservationModel.end_at,
                    end_at > ReservationModel.start_at,
                )
            ) is not None

    def get_conflicted_seat_ids(self, start_at, end_at) -> set[int]:
        with self._session() as session:
            result = session.execute(
                select(ReservationModel.seat_id).where(
                    ReservationModel.status.in_(["PENDING_SIGN_IN", "SIGNED_IN"]),
                    start_at < ReservationModel.end_at,
                    end_at > ReservationModel.start_at,
                )
            )
            return {row[0] for row in result}

    def create_reservation(self, reservation: Reservation, slots: list[ReservationSlot]) -> Reservation:
        with self._write_lock:
            if self.has_reservation_overlap(reservation.seat_id, reservation.start_at, reservation.end_at):
                raise ValueError("slot_conflict")
            with self._session() as session:
                try:
                    model = ReservationModel(
                        student_id=reservation.student_id,
                        seat_id=reservation.seat_id,
                        room_id=reservation.room_id,
                        start_at=reservation.start_at,
                        end_at=reservation.end_at,
                        status=reservation.status,
                    )
                    session.add(model)
                    session.flush()
                    for slot in slots:
                        slot_model = ReservationSlotModel(
                            reservation_id=model.id,
                            seat_id=slot.seat_id,
                            slot_start=slot.slot_start,
                            slot_end=slot.slot_end,
                        )
                        session.add(slot_model)
                        session.flush()
                    session.commit()
                    session.refresh(model)
                    return to_reservation(model)
                except IntegrityError as exc:
                    session.rollback()
                    raise ValueError("slot_conflict") from exc

    def list_reservations_by_student(self, student_id: int) -> list[Reservation]:
        with self._session() as session:
            stmt = (
                select(ReservationModel)
                .where(ReservationModel.student_id == student_id)
                .order_by(ReservationModel.start_at)
            )
            return [to_reservation(model) for model in session.scalars(stmt).all()]

    def list_reservations(self) -> list[Reservation]:
        with self._session() as session:
            stmt = select(ReservationModel).order_by(ReservationModel.start_at.desc())
            return [to_reservation(model) for model in session.scalars(stmt).all()]

    def get_reservation(self, reservation_id: int) -> Reservation | None:
        with self._session() as session:
            model = session.get(ReservationModel, reservation_id)
            return to_reservation(model) if model else None

    def cancel_reservation(self, reservation_id: int, status: str) -> Reservation | None:
        with self._session() as session:
            model = session.get(ReservationModel, reservation_id)
            if model is None:
                return None
            model.status = status
            for slot in session.scalars(
                select(ReservationSlotModel).where(ReservationSlotModel.reservation_id == reservation_id)
            ).all():
                session.delete(slot)
            session.commit()
            return to_reservation(model)

    def update_reservation_status(self, reservation_id: int, status: str) -> Reservation | None:
        with self._session() as session:
            model = session.get(ReservationModel, reservation_id)
            if model is None:
                return None
            model.status = status
            session.commit()
            return to_reservation(model)

    def list_pending_reservations(self) -> list[Reservation]:
        with self._session() as session:
            stmt = select(ReservationModel).where(ReservationModel.status == "PENDING_SIGN_IN")
            return [to_reservation(model) for model in session.scalars(stmt).all()]

    def create_or_update_sign_code(self, room_id: int, sign_date, code: str):
        with self._session() as session:
            model = session.scalar(
                select(RoomSignCodeModel).where(
                    RoomSignCodeModel.room_id == room_id,
                    RoomSignCodeModel.sign_date == sign_date,
                )
            )
            if model is None:
                model = RoomSignCodeModel(room_id=room_id, sign_date=sign_date, code=code)
                session.add(model)
            else:
                model.code = code
            session.commit()
            session.refresh(model)
            return to_sign_code(model)

    def get_sign_code(self, room_id: int, sign_date):
        with self._session() as session:
            model = session.scalar(
                select(RoomSignCodeModel).where(
                    RoomSignCodeModel.room_id == room_id,
                    RoomSignCodeModel.sign_date == sign_date,
                )
            )
            return to_sign_code(model) if model else None

    def create_violation(self, violation):
        with self._session() as session:
            model = ViolationRecordModel(
                student_id=violation.student_id,
                reservation_id=violation.reservation_id,
                violation_type=violation.violation_type,
                occurred_at=violation.occurred_at,
                description=violation.description,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_violation(model)

    def list_violations(self):
        with self._session() as session:
            stmt = select(ViolationRecordModel).order_by(ViolationRecordModel.occurred_at.desc())
            return [to_violation(model) for model in session.scalars(stmt).all()]
