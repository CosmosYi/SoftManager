from __future__ import annotations


def read_int_parameter(repo, key: str, default: int) -> int:
    try:
        raw_value = repo.list_system_parameters().get(key)
    except AttributeError:
        return default

    if raw_value is None:
        return default

    try:
        parsed = int(raw_value)
    except (TypeError, ValueError):
        return default

    return parsed if parsed > 0 else default


__all__ = ["read_int_parameter"]
