from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user_gmail_api_key import UserGmailApiKey
from app.repositories.user import UserRepository
from app.repositories.user_gmail_api_key import UserGmailApiKeyRepository
from app.services.user_gmail_api_key import UserGmailApiKeyService


class GmailApiKeyCreate(BaseModel):
    api_key: str = Field(min_length=1, max_length=255)


class GmailApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    created_at: datetime
    updated_at: datetime


router = APIRouter(prefix="/users", tags=["user Gmail API keys"])


def get_user_gmail_api_key_service(
    session: Session = Depends(get_db),
) -> UserGmailApiKeyService:
    UserGmailApiKey.__table__.create(bind=session.get_bind(), checkfirst=True)
    return UserGmailApiKeyService(
        UserGmailApiKeyRepository(session),
        UserRepository(session),
    )


@router.post(
    "/{user_id}/gmail-api-key",
    response_model=GmailApiKeyResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_gmail_api_key(
    user_id: int,
    data: GmailApiKeyCreate,
    service: UserGmailApiKeyService = Depends(get_user_gmail_api_key_service),
) -> GmailApiKeyResponse:
    try:
        credential = service.create_gmail_api_key(user_id, data.api_key)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    return GmailApiKeyResponse.model_validate(credential)


@router.get(
    "/{user_id}/gmail-api-key",
    response_model=GmailApiKeyResponse,
)
def get_gmail_api_key(
    user_id: int,
    service: UserGmailApiKeyService = Depends(get_user_gmail_api_key_service),
) -> GmailApiKeyResponse:
    try:
        credential = service.get_gmail_api_key(user_id)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    return GmailApiKeyResponse.model_validate(credential)


@router.put(
    "/{user_id}/gmail-api-key",
    response_model=GmailApiKeyResponse,
)
def update_gmail_api_key(
    user_id: int,
    data: GmailApiKeyCreate,
    service: UserGmailApiKeyService = Depends(get_user_gmail_api_key_service),
) -> GmailApiKeyResponse:
    try:
        credential = service.update_gmail_api_key(user_id, data.api_key)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return GmailApiKeyResponse.model_validate(credential)


@router.delete(
    "/{user_id}/gmail-api-key",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_gmail_api_key(
    user_id: int,
    service: UserGmailApiKeyService = Depends(get_user_gmail_api_key_service),
) -> None:
    try:
        service.delete_gmail_api_key(user_id)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
