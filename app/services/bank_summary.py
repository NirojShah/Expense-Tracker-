import re
from collections.abc import Callable, Iterable
from datetime import date
from decimal import Decimal
from typing import Literal

from app.models.bank_summary import DailyBankSummary
from app.repositories.bank_summary import BankSummaryRepository
from app.services.gmail import GmailReaderService
from app.utils.gmail import normalize_email_domains

TransactionType = Literal["debit", "credit"]
ParsedTransaction = tuple[TransactionType, Decimal] | None

_DEBIT_PATTERN = re.compile(
    r"\b(?:debit(?:ed)?|withdraw(?:al|n)?|spent|purchase)\b",
    re.IGNORECASE,
)
_CREDIT_PATTERN = re.compile(
    r"\b(?:credit(?:ed)?|received|deposit(?:ed)?)\b",
    re.IGNORECASE,
)
_CURRENCY_AMOUNT_PATTERN = re.compile(
    r"(?:₹|INR|Rs\.?)\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_LABELED_AMOUNT_PATTERN = re.compile(
    r"\b(?:transaction\s+)?amount\b\s*(?:is|:|-)?\s*"
    r"(?:₹|INR|Rs\.?)?\s*([0-9][0-9,]*(?:\.\d{1,2})?)",
    re.IGNORECASE,
)


def parse_bank_transaction(email: dict[str, str]) -> ParsedTransaction:
    content = f"{email.get('subject', '')}\n{email.get('body', '')}"
    content = re.sub(r"\bcredit\s+card\b", "", content, flags=re.IGNORECASE)

    is_debit = _DEBIT_PATTERN.search(content) is not None
    is_credit = _CREDIT_PATTERN.search(content) is not None
    if not is_debit and not is_credit:
        return None
    if is_debit and is_credit:
        raise ValueError("Bank message contains both debit and credit indicators.")

    amount_match = _CURRENCY_AMOUNT_PATTERN.search(content)
    if amount_match is None:
        amount_match = _LABELED_AMOUNT_PATTERN.search(content)
    if amount_match is None:
        raise ValueError("Bank transaction message does not contain a recognizable amount.")

    amount = Decimal(amount_match.group(1).replace(",", ""))
    transaction_type: TransactionType = "debit" if is_debit else "credit"
    return transaction_type, amount


def sum_bank_transactions(
    emails: Iterable[dict[str, str]],
) -> tuple[Decimal, Decimal]:
    debit = Decimal("0.00")
    credit = Decimal("0.00")

    for email in emails:
        transaction = parse_bank_transaction(email)
        if transaction is None:
            continue

        transaction_type, amount = transaction
        if transaction_type == "debit":
            debit += amount
        else:
            credit += amount

    return debit, credit


class BankSummaryService:
    def __init__(
        self,
        repository: BankSummaryRepository,
        reader_factory: Callable[[], GmailReaderService],
        bank_domains: Iterable[str],
    ) -> None:
        self._repository = repository
        self._reader_factory = reader_factory
        self._bank_domains = normalize_email_domains(bank_domains)

    def get_or_fetch_for_date(self, fetch_date: date) -> DailyBankSummary:
        cached_summary = self._repository.get_for_date(fetch_date)
        if cached_summary is not None:
            return cached_summary

        emails = self._reader_factory().read_bank_emails(self._bank_domains)
        debit, credit = sum_bank_transactions(emails)
        return self._repository.create(fetch_date, debit, credit)
