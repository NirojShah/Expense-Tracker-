from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.core.config import get_bank_domains, get_gmail_credentials
from app.core.database import get_db
from app.models.bank_summary import DailyBankSummary
from app.repositories.bank_summary import BankSummaryRepository
from app.services.bank_summary import BankSummaryService
from app.services.gmail import GmailReaderService


class DailyBankSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    fetch_date: date
    debit: Decimal
    credit: Decimal
    fetched_at: datetime


router = APIRouter(prefix="/mail", tags=["mail"])


def _create_gmail_reader() -> GmailReaderService:
    email_address, app_password = get_gmail_credentials()
    return GmailReaderService(email_address, app_password)


def get_bank_summary_service(
    session: Session = Depends(get_db),
) -> BankSummaryService:
    DailyBankSummary.__table__.create(bind=session.get_bind(), checkfirst=True)
    return BankSummaryService(
        BankSummaryRepository(session),
        _create_gmail_reader,
        get_bank_domains(),
    )


@router.get("/daily-summary", response_model=DailyBankSummaryResponse)
def get_daily_summary(
    service: BankSummaryService = Depends(get_bank_summary_service),
) -> DailyBankSummaryResponse:
    try:
        summary = service.get_or_fetch_for_date(date.today())
    except (RuntimeError, ValueError) as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    return DailyBankSummaryResponse.model_validate(summary)
