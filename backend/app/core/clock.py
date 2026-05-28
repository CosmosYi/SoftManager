from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo


DEFAULT_TIMEZONE = "Asia/Shanghai"


class Clock:
    timezone_name: str

    def now(self) -> datetime:
        raise NotImplementedError

    def aware_now(self) -> datetime:
        raise NotImplementedError


class SystemClock(Clock):
    def __init__(self, timezone_name: str = DEFAULT_TIMEZONE) -> None:
        self.timezone_name = timezone_name
        self._timezone = ZoneInfo(timezone_name)

    def aware_now(self) -> datetime:
        return datetime.now(self._timezone).replace(microsecond=0)

    def now(self) -> datetime:
        return self.aware_now().replace(tzinfo=None)
