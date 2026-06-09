from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from app.domain import ENABLED, OpeningRule, Seat, StudyRoom, User
from app.infrastructure.persistence.inmemory import InMemoryRepository
from app.infrastructure.persistence.sqlalchemy_mappers import roles_to_text
from app.infrastructure.persistence.sqlalchemy_models import (
    AuditLogModel,
    NotificationRecordModel,
    OpeningRuleModel,
    ReservationModel,
    ReservationSlotModel,
    RolePermissionModel,
    RoomSignCodeModel,
    SeatModel,
    StudyRoomModel,
    SystemParameterModel,
    UserModel,
    ViolationRecordModel,
)
from app.infrastructure.persistence.sqlalchemy_repository import SQLAlchemyRepository
from app.infrastructure.security.jwt import hash_password, verify_password


# ── 角色权限 ──────────────────────────────────────────

_ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "student": ("reservation:self",),
    "admin": (
        "room:view", "room:manage",
        "seat:view", "seat:manage",
        "reservation:view", "reservation:operate",
        "violation:view",
    ),
    "sysadmin": (
        "room:view", "room:manage",
        "seat:view", "seat:manage",
        "reservation:view", "reservation:operate",
        "violation:view",
        "rbac:manage",
        "system:param",
    ),
}

_SYSTEM_PARAMETERS: dict[str, str] = {
    "max_reservation_hours": "4",
    "remind_before_minutes": "15",
    "late_remind_minutes": "10",
    "auto_cancel_minutes": "15",
    "agent_auto_reserve_enabled": "1",
    "agent_auto_reserve_auto_confirm_enabled": "1",
}

# ── 用户 ──────────────────────────────────────────────

_STUDENT_PASSWORD = "pass123"
_ADMIN_PASSWORD = "admin123"

_USERS: list[dict[str, object]] = [
    # 学生（软件学院 department_id=1）
    {"id": 1,  "username": "student001", "password": _STUDENT_PASSWORD, "department_id": 1, "roles": ("student",), "real_name": "张三", "credit_score": 100},
    {"id": 2,  "username": "student002", "password": _STUDENT_PASSWORD, "department_id": 1, "roles": ("student",), "real_name": "李四", "credit_score": 90},
    {"id": 3,  "username": "student003", "password": _STUDENT_PASSWORD, "department_id": 1, "roles": ("student",), "real_name": "王五", "credit_score": 75},
    # 学生（电子学院 department_id=2）
    {"id": 4,  "username": "student004", "password": _STUDENT_PASSWORD, "department_id": 2, "roles": ("student",), "real_name": "赵六", "credit_score": 100},
    {"id": 5,  "username": "student005", "password": _STUDENT_PASSWORD, "department_id": 2, "roles": ("student",), "real_name": "孙七", "credit_score": 55},
    # 学生（机械学院 department_id=3）
    {"id": 6,  "username": "student006", "password": _STUDENT_PASSWORD, "department_id": 3, "roles": ("student",), "real_name": "周八", "credit_score": 100},
    # 管理员
    {"id": 900, "username": "admin001", "password": _ADMIN_PASSWORD, "department_id": 1, "roles": ("admin",), "real_name": "管理员甲", "user_type": "ADMIN"},
    {"id": 901, "username": "admin002", "password": _ADMIN_PASSWORD, "department_id": 2, "roles": ("admin",), "real_name": "管理员乙", "user_type": "ADMIN"},
    # 系统管理员
    {"id": 902, "username": "sysadmin", "password": _ADMIN_PASSWORD, "department_id": 1, "roles": ("sysadmin",), "real_name": "系统管理员", "user_type": "ADMIN"},
]

# ── 自习室 ────────────────────────────────────────────

_ROOMS: list[dict[str, object]] = [
    {"id": 10, "name": "图书馆三楼自习室",   "campus": "主校区", "building": "图书馆", "room_no": "3F-01", "open_scope": "ALL"},
    {"id": 20, "name": "图书馆四楼自习室",   "campus": "主校区", "building": "图书馆", "room_no": "4F-01", "open_scope": "ALL"},
    {"id": 30, "name": "软件学院专用自习室", "campus": "主校区", "building": "信息楼", "room_no": "B203",  "open_scope": "DEPARTMENT", "owner_department_id": 1},
    {"id": 40, "name": "电子学院专用自习室", "campus": "主校区", "building": "电信楼", "room_no": "A105",  "open_scope": "DEPARTMENT", "owner_department_id": 2},
    {"id": 50, "name": "教学楼通宵自习室",   "campus": "南校区", "building": "教学楼", "room_no": "201",   "open_scope": "ALL"},
]

# ── 座位 ──────────────────────────────────────────────

_SEATS: list[dict[str, object]] = [
    # 图书馆三楼 (room 10) - 8 个座位
    {"id": 101, "room_id": 10, "seat_no": "A-01", "near_power": True,  "near_window": False},
    {"id": 102, "room_id": 10, "seat_no": "A-02", "near_power": True,  "near_window": False},
    {"id": 103, "room_id": 10, "seat_no": "A-03", "near_power": False, "near_window": True},
    {"id": 104, "room_id": 10, "seat_no": "A-04", "near_power": False, "near_window": True},
    {"id": 105, "room_id": 10, "seat_no": "B-01", "near_power": True,  "near_window": True},
    {"id": 106, "room_id": 10, "seat_no": "B-02", "near_power": False, "near_window": False},
    {"id": 107, "room_id": 10, "seat_no": "B-03", "near_power": True,  "near_window": False},
    {"id": 108, "room_id": 10, "seat_no": "B-04", "near_power": False, "near_window": True},
    # 图书馆四楼 (room 20) - 6 个座位
    {"id": 201, "room_id": 20, "seat_no": "C-01", "near_power": True,  "near_window": True},
    {"id": 202, "room_id": 20, "seat_no": "C-02", "near_power": True,  "near_window": False},
    {"id": 203, "room_id": 20, "seat_no": "C-03", "near_power": False, "near_window": True},
    {"id": 204, "room_id": 20, "seat_no": "C-04", "near_power": False, "near_window": False},
    {"id": 205, "room_id": 20, "seat_no": "C-05", "near_power": True,  "near_window": False},
    {"id": 206, "room_id": 20, "seat_no": "C-06", "near_power": False, "near_window": True},
    # 软件学院 (room 30) - 6 个座位
    {"id": 301, "room_id": 30, "seat_no": "S-01", "near_power": True,  "near_window": True},
    {"id": 302, "room_id": 30, "seat_no": "S-02", "near_power": True,  "near_window": False},
    {"id": 303, "room_id": 30, "seat_no": "S-03", "near_power": False, "near_window": True},
    {"id": 304, "room_id": 30, "seat_no": "S-04", "near_power": True,  "near_window": True},
    {"id": 305, "room_id": 30, "seat_no": "S-05", "near_power": False, "near_window": False},
    {"id": 306, "room_id": 30, "seat_no": "S-06", "near_power": True,  "near_window": False},
    # 电子学院 (room 40) - 5 个座位
    {"id": 401, "room_id": 40, "seat_no": "E-01", "near_power": True,  "near_window": False},
    {"id": 402, "room_id": 40, "seat_no": "E-02", "near_power": False, "near_window": True},
    {"id": 403, "room_id": 40, "seat_no": "E-03", "near_power": True,  "near_window": True},
    {"id": 404, "room_id": 40, "seat_no": "E-04", "near_power": False, "near_window": False},
    {"id": 405, "room_id": 40, "seat_no": "E-05", "near_power": True,  "near_window": False},
    # 教学楼 (room 50) - 5 个座位
    {"id": 501, "room_id": 50, "seat_no": "T-01", "near_power": False, "near_window": False},
    {"id": 502, "room_id": 50, "seat_no": "T-02", "near_power": True,  "near_window": False},
    {"id": 503, "room_id": 50, "seat_no": "T-03", "near_power": False, "near_window": True},
    {"id": 504, "room_id": 50, "seat_no": "T-04", "near_power": True,  "near_window": True},
    {"id": 505, "room_id": 50, "seat_no": "T-05", "near_power": False, "near_window": False},
]

# ── 开放规则 ──────────────────────────────────────────

_OPENING_RULES: list[dict[str, object]] = [
    {"room_id": 10, "open_start": time(7, 0),  "open_end": time(22, 0)},
    {"room_id": 20, "open_start": time(8, 0),  "open_end": time(21, 30)},
    {"room_id": 30, "open_start": time(7, 0),  "open_end": time(22, 0)},
    {"room_id": 40, "open_start": time(8, 0),  "open_end": time(21, 0)},
    {"room_id": 50, "open_start": time(7, 0),  "open_end": time(23, 59)},
]

# ── 辅助：生成演示用日期 ─────────────────────────────

_TODAY = date.today()

def _dt(d: date, h: int, m: int = 0) -> datetime:
    return datetime(d.year, d.month, d.day, h, m)


def seed_repository(repo: InMemoryRepository) -> None:
    """填充 InMemory 仓储的演示数据。"""
    repo.data.role_permissions = dict(_ROLE_PERMISSIONS)
    repo.data.system_parameters = dict(_SYSTEM_PARAMETERS)

    repo.data.users = {}
    for u in _USERS:
        user = User(
            id=int(u["id"]),
            username=str(u["username"]),
            password=hash_password(str(u["password"])),
            department_id=int(u["department_id"]),
            roles=u["roles"],  # type: ignore[arg-type]
            real_name=str(u["real_name"]),
            user_type=str(u.get("user_type", "STUDENT")),
            credit_score=int(u.get("credit_score", 100)),
        )
        repo.data.users[user.id] = user

    repo.data.rooms = {}
    for r in _ROOMS:
        room = StudyRoom(
            id=int(r["id"]),
            name=str(r["name"]),
            campus=str(r["campus"]),
            building=str(r["building"]),
            room_no=str(r["room_no"]),
            open_scope=str(r["open_scope"]),
            owner_department_id=r.get("owner_department_id") if r.get("owner_department_id") is not None else None,
        )
        repo.data.rooms[room.id] = room

    repo.data.seats = {}
    for s in _SEATS:
        seat = Seat(
            id=int(s["id"]),
            room_id=int(s["room_id"]),
            seat_no=str(s["seat_no"]),
            near_power=bool(s["near_power"]),
            near_window=bool(s["near_window"]),
        )
        repo.data.seats[seat.id] = seat

    repo.data.opening_rules = {}
    for rule in _OPENING_RULES:
        repo.data.opening_rules[int(rule["room_id"])] = OpeningRule(
            room_id=int(rule["room_id"]),
            open_start=rule["open_start"],  # type: ignore[arg-type]
            open_end=rule["open_end"],  # type: ignore[arg-type]
            status=ENABLED,
        )


def seed_sqlalchemy_repository(repo: SQLAlchemyRepository, include_demo_activity: bool = False) -> None:
    """填充 SQLAlchemy 仓储的基础数据。

    默认只写入账号、房间、座位、规则、权限和系统参数，保持与内存仓储的测试基线一致。
    演示预约、通知、违约和审计日志属于样例流水数据，应由演示数据脚本显式开启。
    """

    memory = InMemoryRepository()
    seed_repository(memory)

    with repo._session() as session:
        # ── 1. 用户（upsert by username） ──
        for seeded_user in memory.data.users.values():
            model = session.scalar(select(UserModel).where(UserModel.username == seeded_user.username))
            if model is None:
                session.add(UserModel(
                    id=seeded_user.id, username=seeded_user.username, password=seeded_user.password,
                    department_id=seeded_user.department_id, roles=roles_to_text(seeded_user.roles),
                    real_name=seeded_user.real_name, user_type=seeded_user.user_type,
                    status=seeded_user.status, credit_score=seeded_user.credit_score,
                ))
            else:
                # 每次运行自动修正密码（方便开发时重置密码）
                model.password = seeded_user.password
                model.department_id = seeded_user.department_id
                model.roles = roles_to_text(seeded_user.roles)
                model.real_name = seeded_user.real_name
                model.user_type = seeded_user.user_type
                model.status = seeded_user.status
                model.credit_score = seeded_user.credit_score

        # ── 2. 自习室（upsert by id） ──
        for room in memory.data.rooms.values():
            model = session.get(StudyRoomModel, room.id)
            if model is None:
                session.add(StudyRoomModel(
                    id=room.id, name=room.name, campus=room.campus, building=room.building,
                    room_no=room.room_no, open_scope=room.open_scope,
                    owner_department_id=room.owner_department_id, status=room.status,
                ))
            else:
                model.name = room.name
                model.campus = room.campus
                model.building = room.building
                model.room_no = room.room_no
                model.open_scope = room.open_scope
                model.owner_department_id = room.owner_department_id
                model.status = room.status

        # ── 3. 座位（upsert by id） ──
        for seat in memory.data.seats.values():
            model = session.get(SeatModel, seat.id)
            if model is None:
                session.add(SeatModel(
                    id=seat.id, room_id=seat.room_id, seat_no=seat.seat_no,
                    near_power=seat.near_power, near_window=seat.near_window, status=seat.status,
                ))
            else:
                model.room_id = seat.room_id
                model.seat_no = seat.seat_no
                model.near_power = seat.near_power
                model.near_window = seat.near_window
                model.status = seat.status

        # ── 4. 开放规则（upsert by room_id） ──
        for rule in memory.data.opening_rules.values():
            model = session.get(OpeningRuleModel, rule.room_id)
            if model is None:
                session.add(OpeningRuleModel(
                    room_id=rule.room_id, open_start=rule.open_start,
                    open_end=rule.open_end, status=rule.status,
                ))
            else:
                model.open_start = rule.open_start
                model.open_end = rule.open_end
                model.status = rule.status

        # ── 5. 角色权限（只在空表时插入） ──
        if session.scalar(select(RolePermissionModel.id).limit(1)) is None:
            for role, permissions in memory.data.role_permissions.items():
                for permission in permissions:
                    session.add(RolePermissionModel(role=role, permission=permission))

        # ── 6. 系统参数（只在空表时插入） ──
        if session.scalar(select(SystemParameterModel.key).limit(1)) is None:
            for key, value in memory.data.system_parameters.items():
                session.add(SystemParameterModel(key=key, value=value))

        session.flush()

        if include_demo_activity:
            # ── 7. 预约记录（只在空表时插入，可重复运行不会叠加） ──
            if session.scalar(select(ReservationModel.id).limit(1)) is None:
                _insert_demo_reservations(session)

            # ── 8. 通知（只在空表时插入） ──
            if session.scalar(select(NotificationRecordModel.id).limit(1)) is None:
                _insert_demo_notifications(session)

            # ── 9. 违约记录（只在空表时插入） ──
            if session.scalar(select(ViolationRecordModel.id).limit(1)) is None:
                _insert_demo_violations(session)

            # ── 10. 审计日志（只在空表时插入） ──
            if session.scalar(select(AuditLogModel.id).limit(1)) is None:
                _insert_demo_audit_logs(session)

        # ── 签到码 ──
        if session.scalar(select(RoomSignCodeModel.id).where(RoomSignCodeModel.sign_date == _TODAY).limit(1)) is None:
            for room_id in [10, 20, 30, 40, 50]:
                session.add(RoomSignCodeModel(room_id=room_id, sign_date=_TODAY, code=f"{600000 + room_id}"))

        session.commit()


# ── 演示预约数据 ───────────────────────────────────────

def _insert_demo_reservations(session) -> None:
    today = _TODAY
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    two_days_ago = today - timedelta(days=2)

    reservations = [
        # ── 正在进行中的预约（今天） ──
        {"id": 1, "student_id": 1, "seat_id": 101, "room_id": 10,
         "start_at": _dt(today, 8, 0),  "end_at": _dt(today, 12, 0), "status": "SIGNED_IN"},
        {"id": 2, "student_id": 2, "seat_id": 102, "room_id": 10,
         "start_at": _dt(today, 9, 0),  "end_at": _dt(today, 11, 0), "status": "SIGNED_IN"},
        {"id": 3, "student_id": 4, "seat_id": 201, "room_id": 20,
         "start_at": _dt(today, 10, 0), "end_at": _dt(today, 14, 0), "status": "PENDING_SIGN_IN"},
        {"id": 4, "student_id": 1, "seat_id": 301, "room_id": 30,
         "start_at": _dt(today, 14, 0), "end_at": _dt(today, 18, 0), "status": "PENDING_SIGN_IN"},
        {"id": 5, "student_id": 6, "seat_id": 501, "room_id": 50,
         "start_at": _dt(today, 19, 0), "end_at": _dt(today, 22, 0), "status": "PENDING_SIGN_IN"},

        # ── 历史预约（昨天的，已完成/已取消/违约） ──
        {"id": 10, "student_id": 1, "seat_id": 103, "room_id": 10,
         "start_at": _dt(yesterday, 8, 0),  "end_at": _dt(yesterday, 12, 0), "status": "COMPLETED"},
        {"id": 11, "student_id": 2, "seat_id": 104, "room_id": 10,
         "start_at": _dt(yesterday, 9, 0),  "end_at": _dt(yesterday, 11, 0), "status": "COMPLETED"},
        {"id": 12, "student_id": 3, "seat_id": 202, "room_id": 20,
         "start_at": _dt(yesterday, 14, 0), "end_at": _dt(yesterday, 18, 0), "status": "CANCELLED_BY_STUDENT"},
        {"id": 13, "student_id": 5, "seat_id": 401, "room_id": 40,
         "start_at": _dt(yesterday, 8, 0),  "end_at": _dt(yesterday, 10, 0), "status": "NO_SHOW_CANCELLED"},
        {"id": 14, "student_id": 3, "seat_id": 302, "room_id": 30,
         "start_at": _dt(two_days_ago, 10, 0), "end_at": _dt(two_days_ago, 14, 0), "status": "NO_SHOW_CANCELLED"},
        {"id": 15, "student_id": 1, "seat_id": 201, "room_id": 20,
         "start_at": _dt(two_days_ago, 15, 0), "end_at": _dt(two_days_ago, 17, 0), "status": "COMPLETED"},

        # ── 未来预约（明天） ──
        {"id": 20, "student_id": 1, "seat_id": 101, "room_id": 10,
         "start_at": _dt(tomorrow, 8, 0),  "end_at": _dt(tomorrow, 12, 0), "status": "PENDING_SIGN_IN"},
        {"id": 21, "student_id": 2, "seat_id": 301, "room_id": 30,
         "start_at": _dt(tomorrow, 9, 0),  "end_at": _dt(tomorrow, 11, 0), "status": "PENDING_SIGN_IN"},
        {"id": 22, "student_id": 4, "seat_id": 401, "room_id": 40,
         "start_at": _dt(tomorrow, 14, 0), "end_at": _dt(tomorrow, 17, 0), "status": "PENDING_SIGN_IN"},
    ]

    for r in reservations:
        session.add(ReservationModel(
            id=r["id"], student_id=r["student_id"], seat_id=r["seat_id"], room_id=r["room_id"],
            start_at=r["start_at"], end_at=r["end_at"], status=r["status"],
        ))
        # 为每个预约创建时间槽（每小时一个）
        seat_id = r["seat_id"]
        slot_start = r["start_at"]
        while slot_start < r["end_at"]:
            slot_end = min(slot_start + timedelta(hours=1), r["end_at"])
            session.add(ReservationSlotModel(
                reservation_id=r["id"], seat_id=seat_id,
                slot_start=slot_start, slot_end=slot_end,
            ))
            slot_start = slot_end


# ── 演示通知数据 ───────────────────────────────────────

def _insert_demo_notifications(session) -> None:
    today = _TODAY
    yesterday = today - timedelta(days=1)

    notifications = [
        {"id": 1, "receiver_id": 1, "reservation_id": 1, "type": "BEFORE_REMIND",
         "title": "预约即将开始", "content": "您在图书馆三楼自习室 A-01 的预约将于 08:00 开始，请按时前往。",
         "status": "READ", "created_at": _dt(today, 7, 45)},
        {"id": 2, "receiver_id": 2, "reservation_id": 2, "type": "BEFORE_REMIND",
         "title": "预约即将开始", "content": "您在图书馆三楼自习室 A-02 的预约将于 09:00 开始，请按时前往。",
         "status": "SENT", "created_at": _dt(today, 8, 45)},
        {"id": 3, "receiver_id": 4, "reservation_id": 3, "type": "BEFORE_REMIND",
         "title": "预约即将开始", "content": "您在图书馆四楼自习室 C-01 的预约将于 10:00 开始，请按时前往。",
         "status": "SENT", "created_at": _dt(today, 9, 45)},
        {"id": 4, "receiver_id": 5, "reservation_id": 13, "type": "LATE_REMIND",
         "title": "预约尚未签到", "content": "您在电子学院专用自习室 E-01 的预约已开始，请尽快签到以免被取消。",
         "status": "READ", "created_at": _dt(yesterday, 8, 10)},
        {"id": 5, "receiver_id": 1, "reservation_id": 4, "type": "BEFORE_REMIND",
         "title": "预约即将开始", "content": "您在软件学院专用自习室 S-01 的预约将于 14:00 开始，请按时前往。",
         "status": "SENT", "created_at": _dt(today, 13, 45)},
    ]

    for n in notifications:
        session.add(NotificationRecordModel(**n))


# ── 演示违约数据 ───────────────────────────────────────

def _insert_demo_violations(session) -> None:
    yesterday = _TODAY - timedelta(days=1)
    two_days_ago = _TODAY - timedelta(days=2)

    violations = [
        {"id": 1, "student_id": 5, "reservation_id": 13, "violation_type": "NO_SHOW",
         "occurred_at": _dt(yesterday, 10, 5), "description": "预约开始后未在规定时间内签到"},
        {"id": 2, "student_id": 3, "reservation_id": 14, "violation_type": "NO_SHOW",
         "occurred_at": _dt(two_days_ago, 14, 5), "description": "预约开始后未在规定时间内签到"},
    ]

    for v in violations:
        session.add(ViolationRecordModel(**v))


# ── 演示审计日志 ──────────────────────────────────────

def _insert_demo_audit_logs(session) -> None:
    yesterday = _TODAY - timedelta(days=1)
    today = _TODAY

    logs = [
        {"id": 1, "actor_id": 900, "action": "CREATE_ROOM", "target_type": "room", "target_id": 10,
         "detail": "创建自习室：图书馆三楼自习室", "created_at": _dt(yesterday, 9, 0)},
        {"id": 2, "actor_id": 900, "action": "CREATE_SEAT", "target_type": "seat", "target_id": 101,
         "detail": "在图书馆三楼自习室创建座位 A-01", "created_at": _dt(yesterday, 9, 5)},
        {"id": 3, "actor_id": 902, "action": "UPDATE_USER_ROLE", "target_type": "user", "target_id": 900,
         "detail": "将用户 admin001 的角色设置为 admin", "created_at": _dt(yesterday, 10, 0)},
        {"id": 4, "actor_id": 900, "action": "CREATE_SEAT", "target_type": "seat", "target_id": 108,
         "detail": "在图书馆三楼自习室创建座位 B-04", "created_at": _dt(today, 8, 0)},
        {"id": 5, "actor_id": 902, "action": "UPDATE_PARAM", "target_type": "system_param", "target_id": 0,
         "detail": "修改系统参数 max_reservation_hours: 2 -> 4", "created_at": _dt(today, 9, 30)},
    ]

    for log in logs:
        session.add(AuditLogModel(**log))


__all__ = ["seed_repository", "seed_sqlalchemy_repository"]
