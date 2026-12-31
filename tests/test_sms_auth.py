import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.core.auth import create_access_token
from app.core.dependencies import get_current_user
from app.models.user import User


class SmsAuthenticationTests(unittest.TestCase):
    def test_requires_bearer_credentials(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            get_current_user(credentials=None, session=Mock())

        self.assertEqual(raised.exception.status_code, 401)
        self.assertEqual(
            raised.exception.headers,
            {"WWW-Authenticate": "Bearer"},
        )

    def test_rejects_invalid_access_token(self) -> None:
        credentials = SimpleNamespace(credentials="invalid")

        with patch(
            "app.core.dependencies.get_auth_secret",
            return_value="secret",
        ):
            with self.assertRaises(HTTPException) as raised:
                get_current_user(credentials=credentials, session=Mock())

        self.assertEqual(raised.exception.status_code, 401)

    def test_rejects_token_for_deleted_user(self) -> None:
        token = create_access_token(7, "secret")
        credentials = SimpleNamespace(credentials=token)
        session = Mock()

        with (
            patch(
                "app.core.dependencies.get_auth_secret",
                return_value="secret",
            ),
            patch(
                "app.core.dependencies.UserRepository"
            ) as repository_type,
        ):
            repository_type.return_value.get_by_id.return_value = None
            with self.assertRaises(HTTPException) as raised:
                get_current_user(credentials=credentials, session=session)

        self.assertEqual(raised.exception.status_code, 401)

    def test_returns_authenticated_user(self) -> None:
        token = create_access_token(7, "secret")
        credentials = SimpleNamespace(credentials=token)
        session = Mock()
        user = User(id=7, name="Test User", email="test@example.com")

        with (
            patch(
                "app.core.dependencies.get_auth_secret",
                return_value="secret",
            ),
            patch(
                "app.core.dependencies.UserRepository"
            ) as repository_type,
        ):
            repository_type.return_value.get_by_id.return_value = user
            result = get_current_user(credentials=credentials, session=session)

        self.assertIs(result, user)
        repository_type.return_value.get_by_id.assert_called_once_with(7)


if __name__ == "__main__":
    unittest.main()
