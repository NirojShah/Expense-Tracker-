import unittest
import base64
import json
from datetime import timedelta

from app.core.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


class PasswordHashTests(unittest.TestCase):
    def test_hash_password(self) -> None:
        password_hash = hash_password("secret")

        algorithm, iterations, salt, digest = password_hash.split("$")
        self.assertEqual(algorithm, "pbkdf2_sha256")
        self.assertEqual(iterations, "600000")
        self.assertEqual(len(bytes.fromhex(salt)), 16)
        self.assertEqual(len(bytes.fromhex(digest)), 32)

    def test_verifies_matching_password(self) -> None:
        password_hash = hash_password("secret")

        self.assertTrue(verify_password("secret", password_hash))

    def test_rejects_different_password(self) -> None:
        password_hash = hash_password("secret")

        self.assertFalse(verify_password("wrong", password_hash))

    def test_rejects_malformed_password_hash(self) -> None:
        self.assertFalse(verify_password("secret", "invalid"))


class AccessTokenTests(unittest.TestCase):
    def test_create_access_token(self) -> None:
        token = create_access_token(
            user_id=7,
            secret="test-secret",
            expires_delta=timedelta(minutes=5),
        )

        header_segment, payload_segment, signature_segment = token.split(".")
        header = json.loads(
            base64.urlsafe_b64decode(header_segment + "==")
        )
        payload = json.loads(
            base64.urlsafe_b64decode(payload_segment + "==")
        )
        self.assertEqual(header, {"alg": "HS256", "typ": "JWT"})
        self.assertEqual(payload["sub"], "7")
        self.assertEqual(payload["exp"] - payload["iat"], 300)
        self.assertTrue(signature_segment)

    def test_decode_access_token(self) -> None:
        token = create_access_token(7, "test-secret")

        self.assertEqual(decode_access_token(token, "test-secret"), 7)

    def test_rejects_tampered_access_token(self) -> None:
        token = create_access_token(7, "test-secret")
        tampered_token = token[:-1] + ("A" if token[-1] != "A" else "B")

        with self.assertRaisesRegex(ValueError, "Invalid access token"):
            decode_access_token(tampered_token, "test-secret")

    def test_rejects_expired_access_token(self) -> None:
        token = create_access_token(
            7,
            "test-secret",
            expires_delta=timedelta(seconds=-1),
        )

        with self.assertRaisesRegex(ValueError, "expired"):
            decode_access_token(token, "test-secret")


if __name__ == "__main__":
    unittest.main()
