from __future__ import annotations

from datetime import datetime

from app.domain import AuditLogRecord
from app.infrastructure.persistence.inmemory import InMemoryRepository


class AuditLogService:
    def __init__(self, repo: InMemoryRepository, now_provider=None) -> None:
        self.repo = repo
        self.now_provider = now_provider or datetime.now

    def record(self, actor_id: int, action: str, target_type: str, target_id: int, detail: str) -> dict[str, object]:
        item = self.repo.create_audit_log(
            AuditLogRecord(
                id=0,
                actor_id=actor_id,
                action=action,
                target_type=target_type,
                target_id=target_id,
                detail=detail,
                created_at=self.now_provider(),
            )
        )
        return {
            "id": item.id,
            "actorId": item.actor_id,
            "action": item.action,
            "targetType": item.target_type,
            "targetId": item.target_id,
            "detail": item.detail,
            "createdAt": item.created_at,
        }

    def list_logs(self, actor_id: int | None = None, action: str | None = None):
        return [
            {
                "id": item.id,
                "actorId": item.actor_id,
                "action": item.action,
                "targetType": item.target_type,
                "targetId": item.target_id,
                "detail": item.detail,
                "createdAt": item.created_at,
            }
            for item in self.repo.list_audit_logs(actor_id=actor_id, action=action)
        ]

    def list_logs_page(self, limit: int, offset: int, actor_id: int | None = None, action: str | None = None):
        if hasattr(self.repo, "list_audit_logs_page") and hasattr(self.repo, "count_audit_logs"):
            items = self.repo.list_audit_logs_page(limit=limit, offset=offset, actor_id=actor_id, action=action)
            total = self.repo.count_audit_logs(actor_id=actor_id, action=action)
        else:
            all_items = self.repo.list_audit_logs(actor_id=actor_id, action=action)
            items = all_items[offset : offset + limit]
            total = len(all_items)
        return [
            {
                "id": item.id,
                "actorId": item.actor_id,
                "action": item.action,
                "targetType": item.target_type,
                "targetId": item.target_id,
                "detail": item.detail,
                "createdAt": item.created_at,
            }
            for item in items
        ], total


__all__ = ["AuditLogService"]
