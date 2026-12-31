import unittest
from datetime import datetime, timezone
from decimal import Decimal

from app.services.sms import SmsMessage, SmsTransactionService


class SmsTransactionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = SmsTransactionService(("VM-HDFCBK-S",))
        self.received_at = datetime(2026, 12, 31, 8, 0, tzinfo=timezone.utc)

    def test_sums_debit_and_credit_sms_transactions(self) -> None:
        result = self.service.process(
            (
                SmsMessage(
                    sender="vm-hdfcbk-s",
                    body="Rs. 125.50 debited from your account",
                    received_at=self.received_at,
                ),
                SmsMessage(
                    sender="VM-HDFCBK-S",
                    body="INR 50 credited to your account",
                    received_at=self.received_at,
                ),
            )
        )

        self.assertEqual(result.debit_total, Decimal("125.50"))
        self.assertEqual(result.credit_total, Decimal("50.00"))
        self.assertEqual(len(result.transactions), 2)

    def test_ignores_non_transaction_sms(self) -> None:
        result = self.service.process(
            (
                SmsMessage(
                    sender="VM-HDFCBK-S",
                    body="Your monthly statement is ready",
                    received_at=self.received_at,
                ),
            )
        )

        self.assertEqual(result.transactions, ())
        self.assertEqual(result.debit_total, Decimal("0.00"))
        self.assertEqual(result.credit_total, Decimal("0.00"))

    def test_rejects_unconfigured_sender(self) -> None:
        with self.assertRaisesRegex(ValueError, "not in the configured"):
            self.service.process(
                (
                    SmsMessage(
                        sender="UNKNOWN",
                        body="Rs. 100 debited",
                        received_at=self.received_at,
                    ),
                )
            )

    def test_rejects_ambiguous_transaction_sms(self) -> None:
        with self.assertRaisesRegex(ValueError, "both debit and credit"):
            self.service.process(
                (
                    SmsMessage(
                        sender="VM-HDFCBK-S",
                        body="Rs. 100 debited and credited",
                        received_at=self.received_at,
                    ),
                )
            )


if __name__ == "__main__":
    unittest.main()
