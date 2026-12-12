import unittest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.services.user import UserService


class PasswordSecurityTests(unittest.TestCase):
    def test_password_hash_is_salted_and_verified(self) -> None:
        first_hash = hash_password("password123")
        second_hash = hash_password("password123")

        self.assertNotEqual(first_hash, second_hash)
        self.assertTrue(verify_password("password123", first_hash))
        self.assertFalse(verify_password("wrong-password", first_hash))

    def test_malformed_password_hash_is_rejected(self) -> None:
        self.assertFalse(verify_password("password123", "not-a-valid-hash"))


class AccessTokenTests(unittest.TestCase):
    def test_access_token_round_trip(self) -> None:
        token = create_access_token(42, secret_key="test-secret")

        self.assertEqual(decode_access_token(token, secret_key="test-secret"), 42)

    def test_tampered_access_token_is_rejected(self) -> None:
        token = create_access_token(42, secret_key="test-secret")

        with self.assertRaises(ValueError):
            decode_access_token(token + "tampered", secret_key="test-secret")

    def test_expired_access_token_is_rejected(self) -> None:
        token = create_access_token(
            42,
            secret_key="test-secret",
            expires_minutes=-1,
        )

        with self.assertRaises(ValueError):
            decode_access_token(token, secret_key="test-secret")


class FakeUserRepository:
    def __init__(self) -> None:
        self.users: list[User] = []

    def create(self, name: str, email: str, password_hash: str) -> User:
        user = User(
            id=len(self.users) + 1,
            name=name,
            email=email,
            password_hash=password_hash,
        )
        self.users.append(user)
        return user

    def get_by_email(self, email: str) -> User | None:
        return next((user for user in self.users if user.email == email), None)

    def get_by_id(self, user_id: int) -> User | None:
        return next((user for user in self.users if user.id == user_id), None)


class UserAuthenticationServiceTests(unittest.TestCase):
    def test_signup_hashes_password_and_login_normalizes_email(self) -> None:
        service = UserService(FakeUserRepository())

        user = service.create_user(
            name=" Test User ",
            email="TEST@example.com",
            password="password123",
        )

        self.assertEqual(user.name, "Test User")
        self.assertEqual(user.email, "test@example.com")
        self.assertNotEqual(user.password_hash, "password123")
        self.assertIs(
            service.authenticate_user("TEST@example.com", "password123"),
            user,
        )

    def test_login_rejects_an_incorrect_password(self) -> None:
        service = UserService(FakeUserRepository())
        service.create_user(
            name="Test User",
            email="test@example.com",
            password="password123",
        )

        with self.assertRaisesRegex(ValueError, "Invalid email or password"):
            service.authenticate_user("test@example.com", "wrong-password")


if __name__ == "__main__":
    unittest.main()
