from app.models.user_gmail_api_key import UserGmailApiKey
from app.repositories.user import UserRepository
from app.repositories.user_gmail_api_key import UserGmailApiKeyRepository


class UserGmailApiKeyService:
    def __init__(
        self,
        repository: UserGmailApiKeyRepository,
        user_repository: UserRepository,
    ) -> None:
        self._repository = repository
        self._user_repository = user_repository

    def create_gmail_api_key(
        self,
        user_id: int,
        api_key: str,
    ) -> UserGmailApiKey:
        normalized_api_key = api_key.strip()
        if not normalized_api_key:
            raise ValueError("A Gmail API key is required.")
        if self._user_repository.get_by_id(user_id) is None:
            raise LookupError("User not found.")
        if self._repository.get_by_user_id(user_id) is not None:
            raise ValueError("A Gmail API key already exists for this user.")

        return self._repository.create(user_id, normalized_api_key)

    def get_gmail_api_key(self, user_id: int) -> UserGmailApiKey:
        if self._user_repository.get_by_id(user_id) is None:
            raise LookupError("User not found.")

        credential = self._repository.get_by_user_id(user_id)
        if credential is None:
            raise LookupError("Gmail API key not found.")
        return credential

    def delete_gmail_api_key(self, user_id: int) -> None:
        if self._user_repository.get_by_id(user_id) is None:
            raise LookupError("User not found.")
        if not self._repository.delete(user_id):
            raise LookupError("Gmail API key not found.")

    def update_gmail_api_key(
        self,
        user_id: int,
        api_key: str,
    ) -> UserGmailApiKey:
        normalized_api_key = api_key.strip()
        if not normalized_api_key:
            raise ValueError("A Gmail API key is required.")
        if self._user_repository.get_by_id(user_id) is None:
            raise LookupError("User not found.")

        credential = self._repository.update(user_id, normalized_api_key)
        if credential is None:
            raise LookupError("Gmail API key not found.")
        return credential
