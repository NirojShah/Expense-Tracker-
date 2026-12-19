import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.user_gmail_api_key import UserGmailApiKey
from app.repositories.user_gmail_api_key import UserGmailApiKeyRepository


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


if __name__ == "__main__":
    unittest.main()
