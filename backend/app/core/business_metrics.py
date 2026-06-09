from __future__ import annotations

from typing import Protocol


class BusinessMetricsRecorder(Protocol):
    def record_reservation_created(self) -> None: ...
    def record_reservation_cancelled(self, reason: str) -> None: ...
    def record_sign_in_success(self) -> None: ...
    def record_sign_in_failed(self, reason: str) -> None: ...
    def record_violation_recorded(self, violation_type: str) -> None: ...


class _NoopMetricsRecorder:
    def record_reservation_created(self) -> None:
        pass

    def record_reservation_cancelled(self, reason: str) -> None:
        pass

    def record_sign_in_success(self) -> None:
        pass

    def record_sign_in_failed(self, reason: str) -> None:
        pass

    def record_violation_recorded(self, violation_type: str) -> None:
        pass


_recorder: BusinessMetricsRecorder = _NoopMetricsRecorder()


def configure_business_metrics(recorder: BusinessMetricsRecorder) -> None:
    global _recorder
    _recorder = recorder


def record_reservation_created() -> None:
    _recorder.record_reservation_created()


def record_reservation_cancelled(reason: str) -> None:
    _recorder.record_reservation_cancelled(reason)


def record_sign_in_success() -> None:
    _recorder.record_sign_in_success()


def record_sign_in_failed(reason: str) -> None:
    _recorder.record_sign_in_failed(reason)


def record_violation_recorded(violation_type: str) -> None:
    _recorder.record_violation_recorded(violation_type)


__all__ = [
    "configure_business_metrics",
    "record_reservation_cancelled",
    "record_reservation_created",
    "record_sign_in_failed",
    "record_sign_in_success",
    "record_violation_recorded",
]
