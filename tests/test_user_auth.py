import unittest
from datetime import datetime
from unittest.mock import Mock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, raiseload

from app.core.auth import hash_password, verify_password
from app.models.user import User
from app.models.user_gmail_api_key import UserGmailApiKey
from app.repositories.user import UserRepository
from app.services.user import UserService


class UserRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")
        User.__table__.create(self.engine)
        self.session = Session(self.engine)

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_create_with_password_hash(self) -> None:
        user = UserRepository(self.session).create(
            name="Test User",
            email="test@example.com",
            password_hash="password-hash",
        )

        self.assertEqual(user.password_hash, "password-hash")

    def test_create_persists_name_and_email(self) -> None:
        repository = UserRepository(self.session)

        user = repository.create(
            name="Test User",
            email="test@example.com",
        )

        self.assertEqual(user.name, "Test User")
        self.assertEqual(user.email, "test@example.com")

    def test_create_assigns_id_and_created_at(self) -> None:
        user = UserRepository(self.session).create(
            name="Test User",
            email="test@example.com",
        )

        self.assertIsInstance(user.id, int)
        self.assertIsNotNone(user.created_at)

    def test_get_by_id_returns_created_user(self) -> None:
        repository = UserRepository(self.session)
        created = repository.create(
            name="Test User",
            email="test@example.com",
        )

        found = repository.get_by_id(created.id)

        self.assertIsNotNone(found)
        self.assertEqual(found.email, "test@example.com")

    def test_get_by_email_returns_created_user(self) -> None:
        repository = UserRepository(self.session)
        repository.create(
            name="Test User",
            email="test@example.com",
        )

        found = repository.get_by_email("test@example.com")

        self.assertIsNotNone(found)
        self.assertEqual(found.name, "Test User")

    def test_update_changes_user_name(self) -> None:
        repository = UserRepository(self.session)
        created = repository.create(
            name="Test User",
            email="test@example.com",
        )

        updated = repository.update(created.id, name="Updated User")

        self.assertIsNotNone(updated)
        self.assertEqual(updated.name, "Updated User")

    def test_update_changes_user_email(self) -> None:
        repository = UserRepository(self.session)
        created = repository.create(
            name="Test User",
            email="test@example.com",
        )

        updated = repository.update(
            created.id,
            email="updated@example.com",
        )

        self.assertIsNotNone(updated)
        self.assertEqual(updated.email, "updated@example.com")

    def test_update_changes_password_hash(self) -> None:
        repository = UserRepository(self.session)
        created = repository.create(
            name="Test User",
            email="test@example.com",
        )

        updated = repository.update(
            created.id,
            password_hash="new-password-hash",
        )

        self.assertIsNotNone(updated)
        self.assertEqual(updated.password_hash, "new-password-hash")

    def test_update_returns_none_for_missing_user(self) -> None:
        repository = UserRepository(self.session)

        updated = repository.update(999, name="Missing User")

        self.assertIsNone(updated)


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


class UserValidationTests(unittest.TestCase):
    def test_normalizes_user_name(self) -> None:
        user = User(name="  Test User  ", email="test@example.com")

        self.assertEqual(user.name, "Test User")

    def test_rejects_blank_user_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "name is required"):
            User(name="   ", email="test@example.com")

    def test_rejects_oversized_user_name(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot exceed 100"):
            User(name="A" * 101, email="test@example.com")

    def test_rejects_non_string_user_name(self) -> None:
        with self.assertRaisesRegex(TypeError, "name must be a string"):
            User(name=123, email="test@example.com")

    def test_normalizes_user_email(self) -> None:
        user = User(name="Test User", email=" TEST@example.com ")

        self.assertEqual(user.email, "test@example.com")

    def test_rejects_blank_user_email(self) -> None:
        with self.assertRaisesRegex(ValueError, "email is required"):
            User(name="Test User", email="   ")

    def test_rejects_invalid_user_email(self) -> None:
        with self.assertRaisesRegex(ValueError, "email is invalid"):
            User(name="Test User", email="not-an-email")

    def test_rejects_oversized_user_email(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot exceed 255"):
            User(name="Test User", email=f"{'a' * 250}@example.com")

    def test_rejects_non_string_user_email(self) -> None:
        with self.assertRaisesRegex(TypeError, "email must be a string"):
            User(name="Test User", email=123)


class UserSerializationTests(unittest.TestCase):
    def test_to_dict_includes_public_user_fields(self) -> None:
        created_at = datetime(2026, 12, 29, 12, 0)
        user = User(
            id=7,
            name="Test User",
            email="test@example.com",
            created_at=created_at,
        )

        self.assertEqual(
            user.to_dict(),
            {
                "id": 7,
                "name": "Test User",
                "email": "test@example.com",
                "created_at": created_at,
            },
        )

    def test_to_dict_omits_password_hash(self) -> None:
        user = User(
            id=7,
            name="Test User",
            email="test@example.com",
            password_hash="sensitive-hash",
        )

        self.assertNotIn("password_hash", user.to_dict())

    def test_to_dict_omits_gmail_api_key(self) -> None:
        user = User(
            id=7,
            name="Test User",
            email="test@example.com",
            gmail_api_key=UserGmailApiKey(api_key="sensitive-api-key"),
        )

        serialized = user.to_dict()

        self.assertNotIn("gmail_api_key", serialized)
        self.assertNotIn("sensitive-api-key", serialized.values())

    def test_to_dict_handles_unpersisted_user(self) -> None:
        user = User(name="Test User", email="test@example.com")

        serialized = user.to_dict()

        self.assertIsNone(serialized["id"])
        self.assertIsNone(serialized["created_at"])

    def test_to_dict_does_not_load_gmail_relationship(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)
        UserGmailApiKey.__table__.create(engine)

        with Session(engine) as session:
            user = User(
                name="Test User",
                email="test@example.com",
                gmail_api_key=UserGmailApiKey(api_key="secret"),
            )
            session.add(user)
            session.commit()
            user_id = user.id

            session.expunge_all()
            loaded_user = session.query(User).options(
                raiseload(User.gmail_api_key)
            ).filter_by(id=user_id).one()

            self.assertEqual(loaded_user.to_dict()["email"], "test@example.com")
        engine.dispose()

    def test_to_dict_includes_persisted_id_and_creation_time(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)

        with Session(engine) as session:
            user = UserRepository(session).create(
                name="Test User",
                email="test@example.com",
            )

            serialized = user.to_dict()

            self.assertEqual(serialized["id"], user.id)
            self.assertEqual(serialized["created_at"], user.created_at)
        engine.dispose()

    def test_to_dict_returns_independent_snapshot(self) -> None:
        user = User(name="Test User", email="test@example.com")

        first = user.to_dict()
        first["name"] = "Changed"

        self.assertEqual(user.name, "Test User")
        self.assertEqual(user.to_dict()["name"], "Test User")

    def test_to_dict_works_after_user_is_detached(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)

        with Session(engine) as session:
            user = UserRepository(session).create(
                name="Test User",
                email="test@example.com",
            )
            session.expunge(user)

            serialized = user.to_dict()

            self.assertEqual(serialized["email"], "test@example.com")
            self.assertEqual(serialized["id"], user.id)
        engine.dispose()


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

    def test_signup_delegates_password_hashing(self) -> None:
        repository = Mock()
        repository.get_by_email.return_value = None
        repository.create.return_value = Mock()

        with patch.object(User, "set_password", autospec=True) as set_password:
            UserService(repository).signup(
                name="Test User",
                email="test@example.com",
                password="secret",
            )

        set_password.assert_called_once()
        self.assertEqual(set_password.call_args.args[1], "secret")

    def test_login_delegates_password_verification(self) -> None:
        repository = Mock()
        user = User(
            name="Test User",
            email="test@example.com",
            password_hash="password-hash",
        )
        repository.get_by_email.return_value = user

        with patch.object(
            User,
            "check_password",
            autospec=True,
            return_value=True,
        ) as check_password:
            result = UserService(repository).login(
                email="test@example.com",
                password="secret",
            )

        self.assertIs(result, user)
        check_password.assert_called_once_with(user, "secret")


if __name__ == "__main__":
    unittest.main()
