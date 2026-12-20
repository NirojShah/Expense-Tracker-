import hashlib
import hmac
import secrets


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
