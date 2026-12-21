from app.core.auth import hash_password, verify_password
from app.models.user import User
from app.repositories.user import UserRepository


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def create_user(self, name: str, email: str) -> User:
        normalized_email = email.strip().lower()
        if self._repository.get_by_email(normalized_email):
            raise ValueError("A user with this email already exists.")

        return self._repository.create(name=name.strip(), email=normalized_email)

    def signup(self, name: str, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        if self._repository.get_by_email(normalized_email):
            raise ValueError("A user with this email already exists.")
        if not password:
            raise ValueError("A password is required.")

        return self._repository.create(
            name=name.strip(),
            email=normalized_email,
            password_hash=hash_password(password),
        )

    def login(self, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        user = self._repository.get_by_email(normalized_email)
        if (
            user is None
            or user.password_hash is None
            or not verify_password(password, user.password_hash)
        ):
            raise ValueError("Invalid email or password.")

        return user

    def get_user(self, user_id: int) -> User:
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise LookupError("User not found.")
        return user
