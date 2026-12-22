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

        user = User(name=name.strip(), email=normalized_email)
        user.set_password(password)
        return self._repository.create(
            name=user.name,
            email=user.email,
            password_hash=user.password_hash,
        )

    def login(self, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        user = self._repository.get_by_email(normalized_email)
        if (
            user is None
            or not user.check_password(password)
        ):
            raise ValueError("Invalid email or password.")

        return user

    def get_user(self, user_id: int) -> User:
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise LookupError("User not found.")
        return user
