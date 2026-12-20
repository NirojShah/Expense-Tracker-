import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.user import UserRepository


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


if __name__ == "__main__":
    unittest.main()
