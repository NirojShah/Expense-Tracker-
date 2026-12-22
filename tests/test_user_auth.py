import unittest
from unittest.mock import Mock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.auth import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.services.user import UserService


class UserRepositoryTests(unittest.TestCase):
    def test_create_with_password_hash(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)

        with Session(engine) as session:
            user = UserRepository(session).create(
                name="Test User",
                email="test@example.com",
                password_hash="password-hash",
            )

            self.assertEqual(user.password_hash, "password-hash")
        engine.dispose()


class UserPasswordTests(unittest.TestCase):
    def test_set_password_hashes_password(self) -> None:
        user = User(name="Test User", email="test@example.com")

        user.set_password("secret")

        self.assertIsNotNone(user.password_hash)
        self.assertNotEqual(user.password_hash, "secret")
        self.assertTrue(verify_password("secret", user.password_hash))

    def test_check_password_accepts_matching_password(self) -> None:
        user = User(name="Test User", email="test@example.com")
        user.set_password("secret")

        self.assertTrue(user.check_password("secret"))

    def test_check_password_rejects_different_password(self) -> None:
        user = User(name="Test User", email="test@example.com")
        user.set_password("secret")

        self.assertFalse(user.check_password("wrong"))

    def test_check_password_rejects_passwordless_user(self) -> None:
        user = User(name="Test User", email="test@example.com")

        self.assertFalse(user.check_password("secret"))


class UserServiceTests(unittest.TestCase):
    def test_signup(self) -> None:
        repository = Mock()
        repository.get_by_email.return_value = None
        repository.create.return_value = User(
            name="Test User",
            email="test@example.com",
            password_hash="password-hash",
        )

        user = UserService(repository).signup(
            name=" Test User ",
            email=" TEST@example.com ",
            password="secret",
        )

        self.assertEqual(user.email, "test@example.com")
        repository.create.assert_called_once()
        _, create_kwargs = repository.create.call_args
        self.assertEqual(create_kwargs["name"], "Test User")
        self.assertEqual(create_kwargs["email"], "test@example.com")
        self.assertTrue(
            verify_password("secret", create_kwargs["password_hash"])
        )

    def test_login(self) -> None:
        repository = Mock()
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash=hash_password("secret"),
        )
        repository.get_by_email.return_value = user

        result = UserService(repository).login(
            email=" TEST@example.com ",
            password="secret",
        )

        self.assertIs(result, user)
        repository.get_by_email.assert_called_once_with("test@example.com")

    def test_login_rejects_invalid_password(self) -> None:
        repository = Mock()
        repository.get_by_email.return_value = User(
            name="Test User",
            email="test@example.com",
            password_hash=hash_password("secret"),
        )

        with self.assertRaisesRegex(ValueError, "Invalid email or password"):
            UserService(repository).login(
                email="test@example.com",
                password="wrong",
            )


if __name__ == "__main__":
    unittest.main()
