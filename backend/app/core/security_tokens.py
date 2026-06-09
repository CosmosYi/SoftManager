from __future__ import annotations

import base64
from datetime import datetime, timezone
import hmac
import json


JWT_ALGORITHM = "HS256"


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
    normalized_current = current.astimezone(timezone.utc) if current.tzinfo else current.replace(tzinfo=timezone.utc)
    current_ts = int(normalized_current.timestamp())
    if current_ts >= int(payload["exp"]):
        raise ValueError("token_expired")
    return payload


__all__ = ["decode_jwt", "issue_jwt"]
