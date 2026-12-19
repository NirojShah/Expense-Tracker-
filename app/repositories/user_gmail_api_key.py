from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user_gmail_api_key import UserGmailApiKey


class UserGmailApiKeyRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, user_id: int, api_key: str) -> UserGmailApiKey:
        credential = UserGmailApiKey(user_id=user_id, api_key=api_key)
        self._session.add(credential)
        self._session.commit()
        self._session.refresh(credential)
        return credential

    def get_by_user_id(self, user_id: int) -> UserGmailApiKey | None:
        statement = select(UserGmailApiKey).where(
            UserGmailApiKey.user_id == user_id
        )
        return self._session.scalar(statement)

    def update(self, user_id: int, api_key: str) -> UserGmailApiKey | None:
        credential = self.get_by_user_id(user_id)
        if credential is None:
            return None

        credential.api_key = api_key
        self._session.commit()
        self._session.refresh(credential)
        return credential

    def delete(self, user_id: int) -> bool:
        credential = self.get_by_user_id(user_id)
        if credential is None:
            return False

        self._session.delete(credential)
        self._session.commit()
        return True
