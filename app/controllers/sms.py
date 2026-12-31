from datetime import datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import AwareDatetime, BaseModel, Field

from app.core.config import get_sms_bank_senders
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.sms import SmsMessage, SmsTransactionService


class SmsMessageRequest(BaseModel):
    sender: str = Field(min_length=1, max_length=100)
    body: str = Field(min_length=1, max_length=5000)
    received_at: AwareDatetime


class SmsBatchRequest(BaseModel):
    messages: list[SmsMessageRequest] = Field(min_length=1, max_length=500)


class SmsTransactionResponse(BaseModel):
    transaction_type: Literal["debit", "credit"]
    amount: Decimal
    received_at: datetime


class SmsProcessingResponse(BaseModel):
    transactions: list[SmsTransactionResponse]
    debit_total: Decimal
    credit_total: Decimal


class SmsBankSendersResponse(BaseModel):
    senders: list[str]


router = APIRouter(prefix="/sms", tags=["SMS messages"])


def _get_configured_senders() -> tuple[str, ...]:
    try:
        return get_sms_bank_senders()
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


@router.get("/bank-senders", response_model=SmsBankSendersResponse)
def get_bank_sms_senders(
    current_user: User = Depends(get_current_user),
) -> SmsBankSendersResponse:
    return SmsBankSendersResponse(senders=list(_get_configured_senders()))


@router.post("/process", response_model=SmsProcessingResponse)
def process_bank_sms(
    data: SmsBatchRequest,
    current_user: User = Depends(get_current_user),
) -> SmsProcessingResponse:
    service = SmsTransactionService(_get_configured_senders())
    messages = tuple(
        SmsMessage(
            sender=message.sender,
            body=message.body,
            received_at=message.received_at,
        )
        for message in data.messages
    )
    try:
        result = service.process(messages)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    return SmsProcessingResponse(
        transactions=[
            SmsTransactionResponse(
                transaction_type=transaction.transaction_type,
                amount=transaction.amount,
                received_at=transaction.received_at,
            )
            for transaction in result.transactions
        ],
        debit_total=result.debit_total,
        credit_total=result.credit_total,
    )
