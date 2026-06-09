from datetime import datetime
import os

from sqlalchemy import select

from app.infrastructure.persistence.seed import seed_sqlalchemy_repository
from app.infrastructure.persistence.sqlalchemy_models import UserModel
from app.infrastructure.persistence.sqlalchemy_repository import create_sqlalchemy_repository
from app.modules.admin.service import AdminService
from app.modules.audit.service import AuditLogService
from app.modules.auth.service import AuthService
from app.modules.notification.service import NotificationService
from app.modules.rbac.service import RbacService
from app.modules.reservation.service import ReservationService
from app.modules.signin.service import SignInService


def test_sqlalchemy_repository_persists_reservations_across_instances(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'seat.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    auth_service = AuthService(repo)
    reservation_service = ReservationService(repo)

    token, user = auth_service.login("student001", "pass123")
    reservation = reservation_service.create_reservation(
        student_id=user.id,
        seat_id=101,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )

    assert token
    assert reservation.id == 1

    reopened_repo = create_sqlalchemy_repository(database_url)
    reopened_service = ReservationService(reopened_repo)

    history = reopened_service.list_reservation_history(user.id)

    assert len(history) == 1
    assert history[0].seat_id == 101


def test_sqlalchemy_repository_persists_violation_records(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'violation.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    reservation_service = ReservationService(repo)
    sign_service = SignInService(repo)

    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )
    sign_service.auto_cancel_no_show(now=datetime(2099, 5, 1, 18, 16))

    reopened = create_sqlalchemy_repository(database_url)
    reopened_sign_service = SignInService(reopened)
    violations = reopened_sign_service.list_violations()

    assert violations[0].reservation_id == reservation.id


def test_sqlalchemy_repository_persists_notifications(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'notification.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    reservation_service = ReservationService(repo)
    notification_service = NotificationService(repo)

    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2099, 5, 1, 18, 0),
        end_at=datetime(2099, 5, 1, 20, 0),
    )
    notification_service.generate_due_notifications(now=datetime(2099, 5, 1, 17, 45))

    reopened = create_sqlalchemy_repository(database_url)
    reopened_service = NotificationService(reopened)
    notifications = reopened_service.list_notifications(receiver_id=1)

    assert notifications[0].reservation_id == reservation.id
    assert notifications[0].type == "BEFORE_REMIND"


def test_sqlalchemy_repository_updates_rbac_state(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'rbac.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    rbac_service = RbacService(repo)

    role = rbac_service.update_role_permissions("admin", ["room:view"])
    user = rbac_service.update_user_roles(2, ["student", "admin"])

    reopened = create_sqlalchemy_repository(database_url)
    reopened_rbac = RbacService(reopened)
    roles = {item["code"]: item["permissions"] for item in reopened_rbac.list_roles()}
    reopened_user = reopened.get_user(2)

    assert role["permissions"] == ["room:view"]
    assert user["roles"] == ["student", "admin"]
    assert roles["admin"] == ["room:view"]
    assert reopened_user is not None
    assert reopened_user.roles == ("student", "admin")


def test_sqlalchemy_repository_persists_room_opening_rule_and_status(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'room_state.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    admin_service = AdminService(repo)

    room = admin_service.create_room(
        name="扩展自习室",
        campus="主校区",
        building="教学楼H",
        room_no="501",
        open_scope="ALL",
        open_start=datetime.strptime("08:30", "%H:%M").time(),
        open_end=datetime.strptime("21:30", "%H:%M").time(),
        status="ENABLED",
    )
    updated = admin_service.update_room(
        room_id=room.id,
        name=room.name,
        campus=room.campus,
        building=room.building,
        room_no=room.room_no,
        open_scope=room.open_scope,
        open_start=datetime.strptime("09:00", "%H:%M").time(),
        open_end=datetime.strptime("20:00", "%H:%M").time(),
        status="DISABLED",
    )

    reopened = create_sqlalchemy_repository(database_url)
    reopened_admin = AdminService(reopened)
    rooms = {item.id: item for item in reopened_admin.list_rooms()}

    assert updated.status == "DISABLED"
    assert rooms[room.id].status == "DISABLED"
    opening_rule = reopened.get_opening_rule(room.id)
    assert opening_rule is not None
    assert opening_rule.open_start.strftime("%H:%M") == "09:00"
    assert opening_rule.open_end.strftime("%H:%M") == "20:00"


def test_sqlalchemy_repository_persists_audit_logs(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'audit.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    audit_service = AuditLogService(repo)

    created = audit_service.record(
        actor_id=900,
        action="ROOM_CREATED",
        target_type="room",
        target_id=10,
        detail="创建测试自习室",
    )

    reopened = create_sqlalchemy_repository(database_url)
    reopened_audit = AuditLogService(reopened)
    items = reopened_audit.list_logs()

    assert created["action"] == "ROOM_CREATED"
    assert items[0]["targetType"] == "room"


def test_sqlalchemy_repository_persists_created_user_with_hashed_password(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'users.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)
    rbac_service = RbacService(repo)
    auth_service = AuthService(repo)

    created = rbac_service.create_user(
        username="student777",
        password="pass777",
        department_id=7,
        roles=["student"],
        real_name="持久化学生",
        user_type="STUDENT",
        status="ENABLED",
    )

    reopened = create_sqlalchemy_repository(database_url)
    reopened_auth = AuthService(reopened)
    reopened_user = reopened.get_user_by_username("student777")

    assert created["username"] == "student777"
    assert reopened_user is not None
    assert reopened_user.password != "pass777"

    token, user = reopened_auth.login("student777", "pass777")
    assert token
    assert user.username == "student777"


def test_seed_sqlalchemy_repository_repairs_demo_user_passwords(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'repair.db'}"
    repo = create_sqlalchemy_repository(database_url)
    seed_sqlalchemy_repository(repo)

    with repo._session() as session:
        user = session.scalar(select(UserModel).where(UserModel.username == "student001"))
        assert user is not None
        user.password = "legacy-bad-password"
        session.commit()

    seed_sqlalchemy_repository(repo)
    auth_service = AuthService(repo)

    token, user = auth_service.login("student001", "pass123")

    assert token
    assert user.username == "student001"


def test_in_memory_sqlalchemy_repository_does_not_create_project_temp_files(tmp_path) -> None:
    original_cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        repo = create_sqlalchemy_repository("sqlite:///:memory:")
        seed_sqlalchemy_repository(repo)
        user = repo.get_user_by_username("student001")

        assert user is not None
        assert list(tmp_path.glob("file:seat-reservation-*")) == []
    finally:
        os.chdir(original_cwd)
