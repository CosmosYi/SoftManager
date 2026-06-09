from __future__ import annotations

from sqlalchemy import select

from app.domain import AuditLogRecord
from app.infrastructure.persistence.sqlalchemy_mappers import to_audit_log, to_notification
from app.infrastructure.persistence.sqlalchemy_models import AuditLogModel, NotificationRecordModel, SystemParameterModel


class SQLAlchemyRecordOperations:
    def has_notification(self, reservation_id: int, notification_type: str) -> bool:
        with self._session() as session:
            return session.scalar(
                select(NotificationRecordModel.id).where(
                    NotificationRecordModel.reservation_id == reservation_id,
                    NotificationRecordModel.type == notification_type,
                )
            ) is not None

    def create_notification(self, notification):
        with self._session() as session:
            model = NotificationRecordModel(
                receiver_id=notification.receiver_id,
                reservation_id=notification.reservation_id,
                type=notification.type,
                title=notification.title,
                content=notification.content,
                status=notification.status,
                created_at=notification.created_at,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_notification(model)

    def list_notifications_by_receiver(self, receiver_id: int):
        with self._session() as session:
            stmt = (
                select(NotificationRecordModel)
                .where(NotificationRecordModel.receiver_id == receiver_id)
                .order_by(NotificationRecordModel.created_at.desc())
            )
            return [to_notification(model) for model in session.scalars(stmt).all()]

    def list_all_notifications(self, receiver_id: int | None = None, notification_type: str | None = None):
        with self._session() as session:
            stmt = select(NotificationRecordModel)
            if receiver_id is not None:
                stmt = stmt.where(NotificationRecordModel.receiver_id == receiver_id)
            if notification_type is not None:
                stmt = stmt.where(NotificationRecordModel.type == notification_type)
            stmt = stmt.order_by(NotificationRecordModel.created_at.desc())
            return [to_notification(model) for model in session.scalars(stmt).all()]

    def create_audit_log(self, audit_log: AuditLogRecord):
        with self._session() as session:
            model = AuditLogModel(
                actor_id=audit_log.actor_id,
                action=audit_log.action,
                target_type=audit_log.target_type,
                target_id=audit_log.target_id,
                detail=audit_log.detail,
                created_at=audit_log.created_at,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_audit_log(model)

    def list_audit_logs(self, actor_id: int | None = None, action: str | None = None):
        with self._session() as session:
            stmt = select(AuditLogModel)
            if actor_id is not None:
                stmt = stmt.where(AuditLogModel.actor_id == actor_id)
            if action is not None:
                stmt = stmt.where(AuditLogModel.action == action)
            stmt = stmt.order_by(AuditLogModel.created_at.desc())
            return [to_audit_log(model) for model in session.scalars(stmt).all()]

    def list_system_parameters(self) -> dict[str, str]:
        with self._session() as session:
            return {model.key: model.value for model in session.scalars(select(SystemParameterModel)).all()}

    def update_system_parameter(self, key: str, value: str) -> tuple[str, str]:
        with self._session() as session:
            model = session.get(SystemParameterModel, key)
            if model is None:
                model = SystemParameterModel(key=key, value=value)
                session.add(model)
            else:
                model.value = value
            session.commit()
            return key, value
