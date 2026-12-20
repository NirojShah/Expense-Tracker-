import unittest
from datetime import datetime
from unittest.mock import patch
from unittest.mock import Mock

from app.core.auth import decode_access_token
from app.controllers.auth import (
    LoginRequest,
    SignupRequest,
    get_auth_service,
    login,
    signup,
)
from app.main import app
from app.models.user import User


class AuthControllerTests(unittest.TestCase):
    def test_get_auth_service(self) -> None:
        session = Mock()

        service = get_auth_service(session=session)

        self.assertIs(service._repository._session, session)

    def test_signup(self) -> None:
        user = User(
            id=7,
            name="Test User",
            email="test@example.com",
            created_at=datetime.now(),
        )
        service = Mock()
        service.signup.return_value = user

        with patch(
            "app.controllers.auth.get_auth_secret",
            return_value="test-secret",
        ):
            response = signup(
                data=SignupRequest(
                    name="Test User",
                    email="test@example.com",
                    password="secret-password",
                ),
                service=service,
            )

        self.assertEqual(decode_access_token(
            response.access_token,
            "test-secret",
        ), 7)
        self.assertEqual(response.user.email, "test@example.com")
        service.signup.assert_called_once_with(
            "Test User",
            "test@example.com",
            "secret-password",
        )

    def test_login(self) -> None:
        user = User(
            id=7,
            name="Test User",
            email="test@example.com",
            created_at=datetime.now(),
        )
        service = Mock()
        service.login.return_value = user

        with patch(
            "app.controllers.auth.get_auth_secret",
            return_value="test-secret",
        ):
            response = login(
                data=LoginRequest(
                    email="test@example.com",
                    password="secret-password",
                ),
                service=service,
            )

        self.assertEqual(decode_access_token(
            response.access_token,
            "test-secret",
        ), 7)
        self.assertEqual(response.user.email, "test@example.com")
        service.login.assert_called_once_with(
            "test@example.com",
            "secret-password",
        )

    def test_auth_routes_are_registered(self) -> None:
        paths = app.openapi()["paths"]

        self.assertIn("/auth/signup", paths)
        self.assertIn("/auth/login", paths)


if __name__ == "__main__":
    unittest.main()
