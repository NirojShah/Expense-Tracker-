import unittest

from app.core.auth import hash_password, verify_password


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


if __name__ == "__main__":
    unittest.main()
