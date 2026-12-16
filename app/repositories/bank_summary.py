from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.bank_summary import DailyBankSummary


class BankSummaryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_for_date(self, fetch_date: date) -> DailyBankSummary | None:
        return self._session.get(DailyBankSummary, fetch_date)

    def create(
        self,
        fetch_date: date,
        debit: Decimal,
        credit: Decimal,
    ) -> DailyBankSummary:
        summary = DailyBankSummary(
            fetch_date=fetch_date,
            debit=debit,
            credit=credit,
        )
        self._session.add(summary)
        self._session.commit()
        self._session.refresh(summary)
        return summary
