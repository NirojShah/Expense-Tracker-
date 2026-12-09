import os
import unittest
from unittest.mock import patch

from app.core.config import get_database_url


class DatabaseConfigTests(unittest.TestCase):
    def test_normalizes_postgresql_url_to_psycopg(self) -> None:
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://user:pass@localhost/db"}):
            self.assertEqual(
                get_database_url(),
                "postgresql+psycopg://user:pass@localhost/db",
            )

    def test_rejects_non_postgresql_url(self) -> None:
        with patch.dict(os.environ, {"DATABASE_URL": "sqlite:///expense.db"}):
            with self.assertRaises(ValueError):
                get_database_url()

    def test_requires_database_url(self) -> None:
        with patch.dict(os.environ):
            os.environ.pop("DATABASE_URL", None)
            with self.assertRaises(RuntimeError):
                get_database_url()


if __name__ == "__main__":
    unittest.main()
