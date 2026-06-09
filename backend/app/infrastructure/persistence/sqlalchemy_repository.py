from __future__ import annotations

from pathlib import Path
import tempfile
from threading import RLock
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.persistence.sqlalchemy_auth import SQLAlchemyAuthOperations
from app.infrastructure.persistence.sqlalchemy_models import Base
from app.infrastructure.persistence.sqlalchemy_records import SQLAlchemyRecordOperations
from app.infrastructure.persistence.sqlalchemy_reservations import SQLAlchemyReservationOperations
from app.infrastructure.persistence.sqlalchemy_rooms import SQLAlchemyRoomSeatOperations


class SQLAlchemyRepository(
    SQLAlchemyAuthOperations,
    SQLAlchemyRoomSeatOperations,
    SQLAlchemyReservationOperations,
    SQLAlchemyRecordOperations,
):
    def __init__(self, database_url: str) -> None:
        engine_kwargs: dict[str, object] = {}

        if database_url.startswith("sqlite"):
            connect_args = {"check_same_thread": False, "timeout": 10}
            if ":memory:" in database_url:
                # 测试期的内存库转成临时文件库，保留多连接/多线程下更稳定的 SQLite 行为。
                temp_database = Path(tempfile.gettempdir()) / f"seat-reservation-{uuid4().hex}.db"
                database_url = f"sqlite:///{temp_database}"
            engine_kwargs["connect_args"] = connect_args
        else:
            engine_kwargs.update(
                {
                    "pool_size": 20,
                    "max_overflow": 10,
                    "pool_pre_ping": True,
                    "pool_recycle": 3600,
                }
            )

            if database_url.startswith("mysql"):
                engine_kwargs["connect_args"] = {
                    "connect_timeout": 10,
                    "read_timeout": 30,
                    "write_timeout": 30,
                }
            elif database_url.startswith("postgresql"):
                engine_kwargs["connect_args"] = {
                    "connect_timeout": 10,
                }

        self.engine = create_engine(database_url, **engine_kwargs)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(self.engine, expire_on_commit=False)
        self._write_lock = RLock()

    def _session(self) -> Session:
        return self.SessionLocal()


def create_sqlalchemy_repository(database_url: str) -> SQLAlchemyRepository:
    return SQLAlchemyRepository(database_url)
