import unittest

from app.core.auth import hash_password


class PasswordHashTests(unittest.TestCase):
    def test_hash_password(self) -> None:
        password_hash = hash_password("secret")

        algorithm, iterations, salt, digest = password_hash.split("$")
        self.assertEqual(algorithm, "pbkdf2_sha256")
        self.assertEqual(iterations, "600000")
        self.assertEqual(len(bytes.fromhex(salt)), 16)
        self.assertEqual(len(bytes.fromhex(digest)), 32)


if __name__ == "__main__":
    unittest.main()
