from __future__ import annotations

from hashlib import pbkdf2_hmac
import hmac
import os

from app.core.security_tokens import decode_jwt, issue_jwt


PBKDF2_PREFIX = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 310000


def hash_password(password: str, salt: str | None = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    salt_value = salt or os.urandom(16).hex()
    digest = pbkdf2_hmac("sha256", password.encode("utf-8"), salt_value.encode("utf-8"), iterations).hex()
    return f"{PBKDF2_PREFIX}${iterations}${salt_value}${digest}"


def verify_password(password: str, stored_value: str) -> bool:
    if not stored_value.startswith(f"{PBKDF2_PREFIX}$"):
        return hmac.compare_digest(password, stored_value)

    try:
        _, iterations_text, salt, digest = stored_value.split("$", 3)
        expected = hash_password(password, salt=salt, iterations=int(iterations_text))
    except ValueError:
        return False
    return hmac.compare_digest(expected, stored_value)


__all__ = ["decode_jwt", "hash_password", "issue_jwt", "verify_password"]
