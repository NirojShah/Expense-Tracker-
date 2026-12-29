from __future__ import annotations

import re
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.core.auth import hash_password, verify_password
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user_gmail_api_key import UserGmailApiKey

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    gmail_api_key: Mapped[UserGmailApiKey | None] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )

    @validates("name")
    def _validate_name(self, key: str, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("User name must be a string.")
        normalized_name = value.strip()
        if not normalized_name:
            raise ValueError("User name is required.")
        if len(normalized_name) > 100:
            raise ValueError("User name cannot exceed 100 characters.")
        return normalized_name

    @validates("email")
    def _validate_email(self, key: str, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("User email must be a string.")
        normalized_email = value.strip().lower()
        if not normalized_email:
            raise ValueError("User email is required.")
        if len(normalized_email) > 255:
            raise ValueError("User email cannot exceed 255 characters.")
        if EMAIL_PATTERN.fullmatch(normalized_email) is None:
            raise ValueError("User email is invalid.")
        return normalized_email

    def set_password(self, password: str) -> None:
        self.password_hash = hash_password(password)

    def check_password(self, password: str) -> bool:
        if self.password_hash is None:
            return False
        return verify_password(password, self.password_hash)

    def to_dict(self) -> dict[str, int | str | datetime | None]:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "created_at": self.created_at,
        }
