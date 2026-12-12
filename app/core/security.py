import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone


PASSWORD_ALGORITHM = "pbkdf2_sha256"
PASSWORD_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )
    return (
        f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}"
        f"${base64.urlsafe_b64encode(salt).decode('ascii')}"
        f"${base64.urlsafe_b64encode(password_hash).decode('ascii')}"
    )


def verify_password(password: str, encoded_password: str) -> bool:
    try:
        algorithm, iterations, salt, password_hash = encoded_password.split("$")
        if algorithm != PASSWORD_ALGORITHM:
            return False

        salt_bytes = base64.urlsafe_b64decode(salt)
        expected_hash = base64.urlsafe_b64decode(password_hash)
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt_bytes,
            int(iterations),
        )
        return hmac.compare_digest(actual_hash, expected_hash)
    except (TypeError, ValueError):
        return False


def create_access_token(
    user_id: int,
    *,
    secret_key: str | None = None,
    expires_minutes: int = 60,
) -> str:
    key = secret_key or os.getenv("AUTH_SECRET_KEY")
    if not key:
        raise RuntimeError("AUTH_SECRET_KEY must be set to create access tokens.")

    payload = {
        "sub": str(user_id),
        "exp": int(
            (datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)).timestamp()
        ),
    }
    payload_bytes = json.dumps(
        payload,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    encoded_payload = _encode_base64(payload_bytes)
    signature = hmac.new(
        key.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded_payload}.{_encode_base64(signature)}"


def decode_access_token(
    token: str,
    *,
    secret_key: str | None = None,
) -> int:
    key = secret_key or os.getenv("AUTH_SECRET_KEY")
    if not key:
        raise RuntimeError("AUTH_SECRET_KEY must be set to decode access tokens.")

    try:
        encoded_payload, encoded_signature = token.split(".")
        expected_signature = hmac.new(
            key.encode("utf-8"),
            encoded_payload.encode("ascii"),
            hashlib.sha256,
        ).digest()
        actual_signature = _decode_base64(encoded_signature)
        if not hmac.compare_digest(expected_signature, actual_signature):
            raise ValueError("Invalid access token signature.")

        payload = json.loads(_decode_base64(encoded_payload))
        user_id = int(payload["sub"])
        if int(payload["exp"]) <= int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("Access token has expired.")
        return user_id
    except (
        binascii.Error,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as error:
        raise ValueError("Invalid access token.") from error


def _encode_base64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _decode_base64(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)
