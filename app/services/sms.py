from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.services.bank_summary import parse_bank_transaction

TransactionType = Literal["debit", "credit"]


@dataclass(frozen=True)
class SmsMessage:
    sender: str
    body: str
    received_at: datetime


@dataclass(frozen=True)
class SmsTransaction:
    transaction_type: TransactionType
    amount: Decimal
    received_at: datetime


@dataclass(frozen=True)
class SmsProcessingResult:
    transactions: tuple[SmsTransaction, ...]
    debit_total: Decimal
    credit_total: Decimal


class SmsTransactionService:
    def __init__(self, allowed_senders: Iterable[str]) -> None:
        self._allowed_senders = frozenset(
            sender.strip().upper() for sender in allowed_senders
        )
        if not self._allowed_senders:
            raise ValueError("At least one bank SMS sender must be configured.")

    def process(self, messages: Iterable[SmsMessage]) -> SmsProcessingResult:
        transactions: list[SmsTransaction] = []
        debit_total = Decimal("0.00")
        credit_total = Decimal("0.00")

        for message in messages:
            sender = message.sender.strip().upper()
            if sender not in self._allowed_senders:
                raise ValueError(
                    "SMS sender is not in the configured bank sender list."
                )

            parsed = parse_bank_transaction({"body": message.body})
            if parsed is None:
                continue

            transaction_type, amount = parsed
            transactions.append(
                SmsTransaction(
                    transaction_type=transaction_type,
                    amount=amount,
                    received_at=message.received_at,
                )
            )
            if transaction_type == "debit":
                debit_total += amount
            else:
                credit_total += amount

        return SmsProcessingResult(
            transactions=tuple(transactions),
            debit_total=debit_total,
            credit_total=credit_total,
        )
