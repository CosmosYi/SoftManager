from __future__ import annotations

import base64
from datetime import datetime, timezone
from hashlib import pbkdf2_hmac
import hmac
import json
import os


PBKDF2_PREFIX = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 310000
JWT_ALGORITHM = "HS256"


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


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode((value + padding).encode("ascii"))


def issue_jwt(
    *,
    subject: str,
    session_id: str,
    expires_at: datetime,
    secret: str,
    issuer: str,
    issued_at: datetime | None = None,
) -> str:
    issued = (issued_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    expires = expires_at.astimezone(timezone.utc) if expires_at.tzinfo else expires_at.replace(tzinfo=timezone.utc)
    header = {"alg": JWT_ALGORITHM, "typ": "JWT"}
    payload = {
        "sub": subject,
        "sid": session_id,
        "iss": issuer,
        "iat": int(issued.timestamp()),
        "exp": int(expires.timestamp()),
    }
    signing_input = ".".join(
        [
            _b64url_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")),
            _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")),
        ]
    )
    signature = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), "sha256").digest()
    return f"{signing_input}.{_b64url_encode(signature)}"


def decode_jwt(token: str, *, secret: str, issuer: str, now: datetime | None = None) -> dict[str, object]:
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError as exc:
        raise ValueError("invalid_token") from exc

    signing_input = f"{header_b64}.{payload_b64}"
    expected_signature = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), "sha256").digest()
    actual_signature = _b64url_decode(signature_b64)
    if not hmac.compare_digest(expected_signature, actual_signature):
        raise ValueError("invalid_signature")

    header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    if header.get("alg") != JWT_ALGORITHM:
        raise ValueError("invalid_algorithm")
    if payload.get("iss") != issuer:
        raise ValueError("invalid_issuer")

    current = now or datetime.now(timezone.utc)
    current_ts = int((current.astimezone(timezone.utc) if current.tzinfo else current.replace(tzinfo=timezone.utc)).timestamp())
    if current_ts >= int(payload["exp"]):
        raise ValueError("token_expired")
    return payload
