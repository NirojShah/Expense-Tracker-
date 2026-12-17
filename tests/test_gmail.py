import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import Mock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.bank_summary import DailyBankSummary
from app.repositories.bank_summary import BankSummaryRepository
from app.services.bank_summary import (
    BankSummaryService,
    parse_bank_transaction,
    sum_bank_transactions,
)
from app.services.gmail import GmailReaderService
from app.utils.gmail import build_imap_sender_query, normalize_email_domains


class GmailSearchTests(unittest.TestCase):
    def test_builds_sender_query_from_multiple_domains(self) -> None:
        self.assertEqual(
            build_imap_sender_query(("hdfcbank.com", "axisbank.com")),
            '(OR FROM "@hdfcbank.com" FROM "@axisbank.com")',
        )

    def test_normalizes_and_deduplicates_domains(self) -> None:
        self.assertEqual(
            normalize_email_domains((" @HDFCBank.com ", "hdfcbank.com")),
            ("hdfcbank.com",),
        )

    def test_rejects_invalid_domains(self) -> None:
        with self.assertRaises(ValueError):
            normalize_email_domains(("invalid@@domain.com",))


class GmailReaderTests(unittest.TestCase):
    def test_requires_app_password(self) -> None:
        with self.assertRaisesRegex(ValueError, "app password"):
            GmailReaderService("test@gmail.com", "")

    def test_connect_logs_in_and_selects_inbox(self) -> None:
        connection = Mock()
        connection.login.return_value = ("OK", [])
        connection.select.return_value = ("OK", [])

        with patch(
            "app.services.gmail.imaplib.IMAP4_SSL",
            return_value=connection,
        ) as imap:
            reader = GmailReaderService("Test@Gmail.com", "secret")
            result = reader.connect()

        self.assertIs(result, connection)
        imap.assert_called_once_with("imap.gmail.com")
        connection.login.assert_called_once_with("test@gmail.com", "secret")
        connection.select.assert_called_once_with("INBOX")

    def test_connect_shuts_down_after_login_failure(self) -> None:
        connection = Mock()
        connection.login.return_value = ("NO", [])

        with patch(
            "app.services.gmail.imaplib.IMAP4_SSL",
            return_value=connection,
        ):
            reader = GmailReaderService("test@gmail.com", "secret")
            with self.assertRaisesRegex(RuntimeError, "login failed"):
                reader.connect()

        connection.shutdown.assert_called_once_with()

    def test_connect_shuts_down_after_inbox_failure(self) -> None:
        connection = Mock()
        connection.login.return_value = ("OK", [])
        connection.select.return_value = ("NO", [])

        with patch(
            "app.services.gmail.imaplib.IMAP4_SSL",
            return_value=connection,
        ):
            reader = GmailReaderService("test@gmail.com", "secret")
            with self.assertRaisesRegex(RuntimeError, "inbox selection failed"):
                reader.connect()

        connection.shutdown.assert_called_once_with()

    def test_fetch_message_ids_returns_search_results(self) -> None:
        connection = Mock()
        connection.search.return_value = ("OK", [b"10 20"])
        reader = GmailReaderService("test@gmail.com", "secret")
        reader._connection = connection

        message_ids = reader.fetch_message_ids(("hdfcbank.com",))

        self.assertEqual(message_ids, [b"10", b"20"])
        connection.search.assert_called_once_with(
            None,
            'FROM "@hdfcbank.com"',
        )

    def test_read_bank_emails_fetches_and_logs_out(self) -> None:
        connection = Mock()
        connection.search.return_value = ("OK", [b"10"])
        raw_message = (
            b"From: alerts@hdfcbank.com\r\n"
            b"Subject: Transaction alert\r\n"
            b"\r\n"
            b"INR 500.00 debited"
        )
        connection.fetch.return_value = (
            "OK",
            [(b"metadata", raw_message)],
        )
        reader = GmailReaderService("test@gmail.com", "secret")
        reader._connection = connection

        emails = reader.read_bank_emails(("hdfcbank.com",))

        self.assertEqual(emails[0]["subject"], "Transaction alert")
        self.assertIn("INR 500.00 debited", emails[0]["body"])
        connection.fetch.assert_called_once_with(b"10", "(RFC822)")
        connection.logout.assert_called_once_with()
        self.assertIsNone(reader._connection)


class BankTransactionParsingTests(unittest.TestCase):
    def test_sums_debit_and_credit_emails(self) -> None:
        debit_credit = sum_bank_transactions(
            [
                {"subject": "Amount debited", "body": "INR 1,250.50"},
                {"subject": "Amount credited", "body": "Rs. 750.00"},
                {"subject": "Monthly statement", "body": "No transaction"},
            ]
        )

        self.assertEqual(debit_credit, (Decimal("1250.50"), Decimal("750.00")))

    def test_rejects_ambiguous_transaction_direction(self) -> None:
        with self.assertRaisesRegex(ValueError, "both debit and credit"):
            parse_bank_transaction(
                {
                    "subject": "Amount credited and debited",
                    "body": "INR 250.00",
                }
            )

    def test_rejects_transaction_without_amount(self) -> None:
        with self.assertRaisesRegex(ValueError, "recognizable amount"):
            parse_bank_transaction(
                {"subject": "Your account was debited", "body": "Transaction completed"}
            )


class BankSummaryCacheTests(unittest.TestCase):
    def test_same_date_rerun_returns_persisted_totals_without_reading_gmail(self) -> None:
        engine = create_engine("sqlite:///:memory:")
        DailyBankSummary.__table__.create(engine)
        reader = Mock()
        reader.read_bank_emails.return_value = [
            {"subject": "Amount debited", "body": "INR 500.00"},
            {"subject": "Amount credited", "body": "INR 200.00"},
        ]
        reader_factory = Mock(return_value=reader)
        fetch_date = date(2026, 12, 16)

        with Session(engine) as first_session:
            first_result = BankSummaryService(
                BankSummaryRepository(first_session),
                reader_factory,
                ("hdfcbank.com", "axisbank.com"),
            ).get_or_fetch_for_date(fetch_date)

        with Session(engine) as second_session:
            cached_result = BankSummaryService(
                BankSummaryRepository(second_session),
                reader_factory,
                ("hdfcbank.com", "axisbank.com"),
            ).get_or_fetch_for_date(fetch_date)

        self.assertEqual(first_result.debit, Decimal("500.00"))
        self.assertEqual(first_result.credit, Decimal("200.00"))
        self.assertEqual(cached_result.fetch_date, fetch_date)
        reader_factory.assert_called_once()
        reader.read_bank_emails.assert_called_once_with(
            ("hdfcbank.com", "axisbank.com")
        )


if __name__ == "__main__":
    unittest.main()
