import unittest
from unittest.mock import Mock

from app.controllers.auth import get_auth_service


class AuthControllerTests(unittest.TestCase):
    def test_get_auth_service(self) -> None:
        session = Mock()

        service = get_auth_service(session=session)

        self.assertIs(service._repository._session, session)


if __name__ == "__main__":
    unittest.main()
