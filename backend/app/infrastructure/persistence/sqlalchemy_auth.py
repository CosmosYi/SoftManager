from __future__ import annotations

from datetime import datetime
import secrets

from sqlalchemy import select

from app.domain import User
from app.infrastructure.persistence.sqlalchemy_mappers import roles_to_text, to_user
from app.infrastructure.persistence.sqlalchemy_models import RolePermissionModel, SessionModel, UserModel
from app.infrastructure.security.jwt import hash_password, verify_password


class SQLAlchemyAuthOperations:
    def get_user(self, user_id: int) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            return to_user(model) if model else None

    def get_user_by_username(self, username: str) -> User | None:
        with self._session() as session:
            model = session.scalar(select(UserModel).where(UserModel.username == username))
            return to_user(model) if model else None

    def authenticate_user(self, username: str, password: str) -> User | None:
        user = self.get_user_by_username(username)
        if user is None or not verify_password(password, user.password):
            return None
        return user

    def create_session(self, user_id: int, created_at: datetime, expires_at: datetime) -> str:
        token = secrets.token_hex(16)
        with self._session() as session:
            session.add(SessionModel(token=token, user_id=user_id, created_at=created_at, expires_at=expires_at))
            session.commit()
        return token

    def get_user_by_token(self, token: str, now: datetime) -> User | None:
        with self._session() as session:
            session_model = session.get(SessionModel, token)
            if session_model is None:
                return None
            if session_model.expires_at <= now:
                session.delete(session_model)
                session.commit()
                return None
            user_model = session.get(UserModel, session_model.user_id)
            return to_user(user_model) if user_model else None

    def get_permissions_for_user(self, user_id: int) -> list[str]:
        user = self.get_user(user_id)
        if user is None:
            return []
        with self._session() as session:
            permissions: set[str] = set()
            for role in user.roles:
                rows = session.scalars(
                    select(RolePermissionModel.permission).where(RolePermissionModel.role == role)
                ).all()
                permissions.update(rows)
            return sorted(permissions)

    def list_roles(self) -> dict[str, list[str]]:
        with self._session() as session:
            result: dict[str, list[str]] = {}
            rows = session.scalars(select(RolePermissionModel)).all()
            for row in rows:
                result.setdefault(row.role, []).append(row.permission)
            return {role: sorted(permissions) for role, permissions in result.items()}

    def update_role_permissions(self, role: str, permissions: list[str]) -> tuple[str, list[str]]:
        with self._session() as session:
            for row in session.scalars(select(RolePermissionModel).where(RolePermissionModel.role == role)).all():
                session.delete(row)
            for permission in permissions:
                session.add(RolePermissionModel(role=role, permission=permission))
            session.commit()
            return role, permissions

    def update_user_roles(self, user_id: int, roles: list[str]) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None
            model.roles = roles_to_text(tuple(roles))
            session.commit()
            return to_user(model)

    def list_users(self) -> list[User]:
        with self._session() as session:
            return [to_user(model) for model in session.scalars(select(UserModel).order_by(UserModel.id)).all()]

    def create_user(
        self,
        username: str,
        password: str,
        department_id: int,
        roles: list[str],
        real_name: str,
        user_type: str,
        status: str,
    ) -> User:
        with self._session() as session:
            if session.scalar(select(UserModel.id).where(UserModel.username == username)) is not None:
                raise ValueError("username_exists")
            model = UserModel(
                username=username,
                password=hash_password(password),
                department_id=department_id,
                roles=roles_to_text(tuple(roles)),
                real_name=real_name,
                user_type=user_type,
                status=status,
            )
            session.add(model)
            session.commit()
            session.refresh(model)
            return to_user(model)

    def update_user(self, user_id: int, department_id: int, status: str, real_name: str) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None
            model.department_id = department_id
            model.status = status
            model.real_name = real_name
            session.commit()
            return to_user(model)

    def update_user_credit_score(self, user_id: int, credit_score: int) -> User | None:
        with self._session() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return None
            model.credit_score = max(0, min(100, credit_score))
            session.commit()
            return to_user(model)
