import unittest
from datetime import datetime
from unittest.mock import Mock

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_gmail_api_key import UserGmailApiKey
from app.repositories.user_gmail_api_key import UserGmailApiKeyRepository
from app.services.user_gmail_api_key import UserGmailApiKeyService
from app.controllers.user_gmail_api_key import (
    GmailApiKeyCreate,
    create_gmail_api_key,
    delete_gmail_api_key,
    get_gmail_api_key,
    update_gmail_api_key,
)


class UserGmailApiKeyRepositoryTests(unittest.TestCase):
    def test_create(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)
        UserGmailApiKey.__table__.create(engine)

        with Session(engine) as session:
            session.add(User(name="Test User", email="test@example.com"))
            session.commit()

            credential = UserGmailApiKeyRepository(session).create(
                user_id=1,
                api_key="secret",
            )

            self.assertEqual(credential.user_id, 1)
            self.assertEqual(credential.api_key, "secret")
        engine.dispose()


class UserGmailApiKeyRelationshipTests(unittest.TestCase):
    def test_user_accesses_gmail_api_key(self) -> None:
        credential = UserGmailApiKey(api_key="secret")
        user = User(
            name="Test User",
            email="test@example.com",
            gmail_api_key=credential,
        )

        self.assertIs(user.gmail_api_key, credential)

    def test_gmail_api_key_accesses_user(self) -> None:
        credential = UserGmailApiKey(api_key="secret")
        user = User(
            name="Test User",
            email="test@example.com",
            gmail_api_key=credential,
        )

        self.assertIs(credential.user, user)

    def test_assigning_user_from_credential_updates_reverse_side(self) -> None:
        user = User(name="Test User", email="test@example.com")
        credential = UserGmailApiKey(api_key="secret")

        credential.user = user

        self.assertIs(user.gmail_api_key, credential)

    def test_relationship_persists_and_loads_from_database(self) -> None:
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

        with Session(engine) as session:
            loaded_user = session.get(User, user_id)

            self.assertIsNotNone(loaded_user)
            self.assertEqual(loaded_user.gmail_api_key.api_key, "secret")
            self.assertIs(loaded_user.gmail_api_key.user, loaded_user)
        engine.dispose()

    def test_persisted_relationship_sets_matching_foreign_key(self) -> None:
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

            self.assertEqual(user.gmail_api_key.user_id, user.id)
        engine.dispose()

    def test_removing_relationship_deletes_orphaned_credential(self) -> None:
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
            credential_id = user.gmail_api_key.id

            user.gmail_api_key = None
            session.commit()

            self.assertIsNone(session.get(UserGmailApiKey, credential_id))
            self.assertIsNotNone(session.get(User, user.id))
        engine.dispose()

    def test_database_enforces_one_credential_per_user(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)
        UserGmailApiKey.__table__.create(engine)

        with Session(engine) as session:
            user = User(
                name="Test User",
                email="test@example.com",
                gmail_api_key=UserGmailApiKey(api_key="old-secret"),
            )
            session.add(user)
            session.commit()
            session.add(
                UserGmailApiKey(user_id=user.id, api_key="duplicate-secret")
            )

            with self.assertRaises(IntegrityError):
                session.commit()
            session.rollback()

            self.assertEqual(user.gmail_api_key.api_key, "old-secret")
        engine.dispose()

    def test_deleting_credential_preserves_user(self) -> None:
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

            session.delete(user.gmail_api_key)
            session.commit()

            self.assertIsNotNone(session.get(User, user_id))
            self.assertIsNone(user.gmail_api_key)
        engine.dispose()

    def test_deleting_user_cascades_gmail_api_key(self) -> None:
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
            credential_id = user.gmail_api_key.id

            session.delete(user)
            session.commit()

            self.assertIsNone(session.get(UserGmailApiKey, credential_id))
        engine.dispose()


class UserGmailApiKeyServiceTests(unittest.TestCase):
    def test_create_gmail_api_key(self) -> None:
        repository = Mock()
        repository.get_by_user_id.return_value = None
        credential = UserGmailApiKey(user_id=1, api_key="secret")
        repository.create.return_value = credential
        user_repository = Mock()
        user_repository.get_by_id.return_value = Mock()

        result = UserGmailApiKeyService(
            repository,
            user_repository,
        ).create_gmail_api_key(user_id=1, api_key=" secret ")

        self.assertIs(result, credential)
        repository.create.assert_called_once_with(1, "secret")

    def test_get_gmail_api_key(self) -> None:
        repository = Mock()
        credential = UserGmailApiKey(user_id=1, api_key="secret")
        repository.get_by_user_id.return_value = credential
        user_repository = Mock()
        user_repository.get_by_id.return_value = Mock()

        result = UserGmailApiKeyService(
            repository,
            user_repository,
        ).get_gmail_api_key(user_id=1)

        self.assertIs(result, credential)

    def test_update_gmail_api_key(self) -> None:
        repository = Mock()
        credential = UserGmailApiKey(user_id=1, api_key="new-secret")
        repository.update.return_value = credential
        user_repository = Mock()
        user_repository.get_by_id.return_value = Mock()

        result = UserGmailApiKeyService(
            repository,
            user_repository,
        ).update_gmail_api_key(user_id=1, api_key=" new-secret ")

        self.assertIs(result, credential)
        repository.update.assert_called_once_with(1, "new-secret")

    def test_delete_gmail_api_key(self) -> None:
        repository = Mock()
        repository.delete.return_value = True
        user_repository = Mock()
        user_repository.get_by_id.return_value = Mock()

        UserGmailApiKeyService(
            repository,
            user_repository,
        ).delete_gmail_api_key(user_id=1)

        repository.delete.assert_called_once_with(1)


class UserGmailApiKeyControllerTests(unittest.TestCase):
    def test_create_gmail_api_key(self) -> None:
        now = datetime.now()
        credential = UserGmailApiKey(
            user_id=1,
            api_key="secret",
            created_at=now,
            updated_at=now,
        )
        service = Mock()
        service.create_gmail_api_key.return_value = credential

        response = create_gmail_api_key(
            user_id=1,
            data=GmailApiKeyCreate(api_key="secret"),
            service=service,
        )

        self.assertEqual(response.user_id, 1)
        service.create_gmail_api_key.assert_called_once_with(1, "secret")

    def test_get_gmail_api_key(self) -> None:
        now = datetime.now()
        credential = UserGmailApiKey(
            user_id=1,
            api_key="secret",
            created_at=now,
            updated_at=now,
        )
        service = Mock()
        service.get_gmail_api_key.return_value = credential

        response = get_gmail_api_key(user_id=1, service=service)

        self.assertEqual(response.user_id, 1)
        service.get_gmail_api_key.assert_called_once_with(1)

    def test_update_gmail_api_key(self) -> None:
        now = datetime.now()
        credential = UserGmailApiKey(
            user_id=1,
            api_key="new-secret",
            created_at=now,
            updated_at=now,
        )
        service = Mock()
        service.update_gmail_api_key.return_value = credential

        response = update_gmail_api_key(
            user_id=1,
            data=GmailApiKeyCreate(api_key="new-secret"),
            service=service,
        )

        self.assertEqual(response.user_id, 1)
        service.update_gmail_api_key.assert_called_once_with(1, "new-secret")

    def test_delete_gmail_api_key(self) -> None:
        service = Mock()

        delete_gmail_api_key(user_id=1, service=service)

        service.delete_gmail_api_key.assert_called_once_with(1)

    def test_get_by_user_id(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)
        UserGmailApiKey.__table__.create(engine)

        with Session(engine) as session:
            session.add(User(name="Test User", email="test@example.com"))
            session.commit()
            repository = UserGmailApiKeyRepository(session)
            repository.create(user_id=1, api_key="secret")

            credential = repository.get_by_user_id(1)

            self.assertIsNotNone(credential)
            self.assertEqual(credential.api_key, "secret")
        engine.dispose()

    def test_update(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)
        UserGmailApiKey.__table__.create(engine)

        with Session(engine) as session:
            session.add(User(name="Test User", email="test@example.com"))
            session.commit()
            repository = UserGmailApiKeyRepository(session)
            repository.create(user_id=1, api_key="old-secret")

            credential = repository.update(user_id=1, api_key="new-secret")

            self.assertIsNotNone(credential)
            self.assertEqual(credential.api_key, "new-secret")
        engine.dispose()

    def test_delete(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        User.__table__.create(engine)
        UserGmailApiKey.__table__.create(engine)

        with Session(engine) as session:
            session.add(User(name="Test User", email="test@example.com"))
            session.commit()
            repository = UserGmailApiKeyRepository(session)
            repository.create(user_id=1, api_key="secret")

            deleted = repository.delete(user_id=1)

            self.assertTrue(deleted)
            self.assertIsNone(repository.get_by_user_id(1))
        engine.dispose()


if __name__ == "__main__":
    unittest.main()
