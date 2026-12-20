from datetime import datetime
from unittest.mock import patch

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import create_access_token
from app.core.config import get_auth_secret
from app.repositories.user import UserRepository
from app.services.user import UserService


class SignupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserResponse


router = APIRouter(prefix="/auth", tags=["authentication"])


def get_auth_service(session: Session = Depends(get_db)) -> UserService:
    return UserService(UserRepository(session))


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    data: SignupRequest,
    service: UserService = Depends(get_auth_service),
) -> AuthResponse:
    try:
        user = service.signup(data.name, data.email, data.password)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    return AuthResponse(
        access_token=create_access_token(user.id, get_auth_secret()),
        user=AuthUserResponse.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
def login(
    data: LoginRequest,
    service: UserService = Depends(get_auth_service),
) -> AuthResponse:
    try:
        user = service.login(data.email, data.password)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        ) from error

    return AuthResponse(
        access_token=create_access_token(user.id, get_auth_secret()),
        user=AuthUserResponse.model_validate(user),
    )
