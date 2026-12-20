import base64
import binascii
import hashlib
import hmac
import json
import secrets
import time
from datetime import timedelta


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("A password is required.")

    iterations = 600_000
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        iterations,
    )
    return (
        f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, digest_text = (
            password_hash.split("$")
        )
        iterations = int(iterations_text)
        salt = bytes.fromhex(salt_text)
        expected_digest = bytes.fromhex(digest_text)
    except (TypeError, ValueError):
        return False

    if algorithm != "pbkdf2_sha256" or iterations <= 0:
        return False

    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        iterations,
    )
    return hmac.compare_digest(candidate_digest, expected_digest)


def create_access_token(
    user_id: int,
    secret: str,
    expires_delta: timedelta | None = None,
) -> str:
    if expires_delta is None:
        expires_delta = timedelta(minutes=15)

    issued_at = int(time.time())
    payload = {
        "sub": str(user_id),
        "iat": issued_at,
        "exp": issued_at + int(expires_delta.total_seconds()),
    }
    header_segment = base64.urlsafe_b64encode(
        json.dumps(
            {"alg": "HS256", "typ": "JWT"},
            separators=(",", ":"),
        ).encode()
    ).decode().rstrip("=")
    payload_segment = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode()
    ).decode().rstrip("=")
    signing_input = f"{header_segment}.{payload_segment}"
    signature = hmac.new(
        secret.encode(),
        signing_input.encode(),
        hashlib.sha256,
    ).digest()
    signature_segment = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{signing_input}.{signature_segment}"


def decode_access_token(token: str, secret: str) -> int:
    try:
        header_segment, payload_segment, signature_segment = token.split(".")
        signing_input = f"{header_segment}.{payload_segment}"
        signature = base64.urlsafe_b64decode(
            signature_segment + "=" * (-len(signature_segment) % 4)
        )
        expected_signature = hmac.new(
            secret.encode(),
            signing_input.encode(),
            hashlib.sha256,
        ).digest()
    except (binascii.Error, TypeError, ValueError):
        raise ValueError("Invalid access token.") from None

    if not hmac.compare_digest(signature, expected_signature):
        raise ValueError("Invalid access token.")

    try:
        header = json.loads(
            base64.urlsafe_b64decode(
                header_segment + "=" * (-len(header_segment) % 4)
            )
        )
        payload = json.loads(
            base64.urlsafe_b64decode(
                payload_segment + "=" * (-len(payload_segment) % 4)
            )
        )
        if header.get("alg") != "HS256":
            raise ValueError("Invalid access token.")
        user_id = int(payload["sub"])
        expires_at = int(payload["exp"])
    except (binascii.Error, KeyError, TypeError, ValueError):
        raise ValueError("Invalid access token.") from None

    if expires_at <= int(time.time()):
        raise ValueError("Access token has expired.")

    return user_id
