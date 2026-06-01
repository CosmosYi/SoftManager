from __future__ import annotations

import pytest

from app.api.middleware.rate_limit import reset_rate_limiter


@pytest.fixture(autouse=True)
def reset_rate_limiter_between_tests():
    reset_rate_limiter()
