import os
import unittest
from unittest.mock import patch

from app.core.config import (
    get_ai_provider_name,
    get_auth_secret,
    get_bank_domains,
    get_database_url,
    get_gmail_credentials,
    get_sms_bank_senders,
)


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


class AIProviderConfigTests(unittest.TestCase):
    def test_normalizes_ai_provider_name(self) -> None:
        with patch.dict(os.environ, {"AI_PROVIDER": " Gemini "}):
            self.assertEqual(get_ai_provider_name(), "gemini")

    def test_requires_ai_provider_name(self) -> None:
        with patch.dict(os.environ):
            os.environ.pop("AI_PROVIDER", None)
            with self.assertRaises(RuntimeError):
                get_ai_provider_name()


class AuthConfigTests(unittest.TestCase):
    def test_returns_auth_secret(self) -> None:
        with patch.dict(os.environ, {"AUTH_SECRET_KEY": "test-secret"}):
            self.assertEqual(get_auth_secret(), "test-secret")

    def test_requires_auth_secret(self) -> None:
        with patch.dict(os.environ):
            os.environ.pop("AUTH_SECRET_KEY", None)
            with self.assertRaises(RuntimeError):
                get_auth_secret()


class GmailConfigTests(unittest.TestCase):
    def test_resolves_bank_aliases_and_accepts_sender_domains(self) -> None:
        with patch.dict(
            os.environ,
            {"BANKS": "hdfc, idfc, axis, alerts.example.com"},
        ):
            self.assertEqual(
                get_bank_domains(),
                (
                    "hdfcbank.com",
                    "idfcfirstbank.com",
                    "axisbank.com",
                    "alerts.example.com",
                ),
            )

    def test_rejects_unknown_bank_alias(self) -> None:
        with patch.dict(os.environ, {"BANKS": "unknown"}):
            with self.assertRaises(ValueError):
                get_bank_domains()

    def test_requires_gmail_credentials(self) -> None:
        with patch.dict(os.environ):
            os.environ.pop("GMAIL_EMAIL", None)
            os.environ.pop("GMAIL_APP_PASSWORD", None)
            with self.assertRaises(RuntimeError):
                get_gmail_credentials()


class SmsConfigTests(unittest.TestCase):
    def test_normalizes_and_deduplicates_bank_sender_ids(self) -> None:
        with patch.dict(
            os.environ,
            {"SMS_BANK_SENDERS": " VM-HDFCBK-S,vm-hdfcbk-s, +919876543210 "},
        ):
            self.assertEqual(
                get_sms_bank_senders(),
                ("VM-HDFCBK-S", "+919876543210"),
            )

    def test_rejects_invalid_bank_sender_id(self) -> None:
        with patch.dict(os.environ, {"SMS_BANK_SENDERS": "bank sender"}):
            with self.assertRaises(ValueError):
                get_sms_bank_senders()

    def test_requires_bank_sender_ids(self) -> None:
        with patch.dict(os.environ):
            os.environ.pop("SMS_BANK_SENDERS", None)
            with self.assertRaises(RuntimeError):
                get_sms_bank_senders()


if __name__ == "__main__":
    unittest.main()
