import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi import HTTPException

from app.controllers.sms import (
    SmsBatchRequest,
    SmsMessageRequest,
    get_bank_sms_senders,
    process_bank_sms,
)
from app.main import app
from app.models.user import User


class SmsControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.user = User(id=3, name="Test User", email="test@example.com")

    def test_lists_configured_senders_for_authenticated_user(self) -> None:
        with patch(
            "app.controllers.sms.get_sms_bank_senders",
            return_value=("VM-HDFCBK-S",),
        ):
            response = get_bank_sms_senders(current_user=self.user)

        self.assertEqual(response.senders, ["VM-HDFCBK-S"])

    def test_process_returns_parsed_totals_without_message_content(self) -> None:
        request = SmsBatchRequest(
            messages=[
                SmsMessageRequest(
                    sender="VM-HDFCBK-S",
                    body="Rs. 250 debited from your account",
                    received_at=datetime(
                        2026,
                        12,
                        31,
                        8,
                        0,
                        tzinfo=timezone.utc,
                    ),
                )
            ]
        )

        with patch(
            "app.controllers.sms.get_sms_bank_senders",
            return_value=("VM-HDFCBK-S",),
        ):
            response = process_bank_sms(request, current_user=self.user)

        self.assertEqual(response.debit_total, 250)
        self.assertEqual(response.credit_total, 0)
        self.assertEqual(len(response.transactions), 1)
        self.assertNotIn("body", response.model_dump())
        self.assertNotIn("sender", response.model_dump())

    def test_rejects_unconfigured_sender(self) -> None:
        request = SmsBatchRequest(
            messages=[
                SmsMessageRequest(
                    sender="UNKNOWN",
                    body="Rs. 250 debited",
                    received_at=datetime.now(timezone.utc),
                )
            ]
        )

        with (
            patch(
                "app.controllers.sms.get_sms_bank_senders",
                return_value=("VM-HDFCBK-S",),
            ),
            self.assertRaises(HTTPException) as raised,
        ):
            process_bank_sms(request, current_user=self.user)

        self.assertEqual(raised.exception.status_code, 422)

    def test_reports_missing_sender_configuration(self) -> None:
        with (
            patch(
                "app.controllers.sms.get_sms_bank_senders",
                side_effect=RuntimeError("SMS_BANK_SENDERS is missing."),
            ),
            self.assertRaises(HTTPException) as raised,
        ):
            get_bank_sms_senders(current_user=self.user)

        self.assertEqual(raised.exception.status_code, 503)

    def test_sms_routes_are_registered(self) -> None:
        paths = app.openapi()["paths"]

        self.assertIn("/sms/bank-senders", paths)
        self.assertIn("/sms/process", paths)

    def test_rejects_naive_message_timestamp(self) -> None:
        with self.assertRaises(ValueError):
            SmsMessageRequest(
                sender="VM-HDFCBK-S",
                body="Rs. 250 debited",
                received_at="2026-12-31T08:00:00",
            )


if __name__ == "__main__":
    unittest.main()
