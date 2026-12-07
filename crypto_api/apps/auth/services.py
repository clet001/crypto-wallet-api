"""Business service layer for user registration and authentication."""

from typing import Any

from lenapi.authentication import register_user

from crypto_api.apps.auth.schemas import UserRegistration


class AuthService:
    """Application service handling account registration."""

    def register(self, data: UserRegistration) -> dict[str, Any]:
        """Register a new user configured for JWT authentication."""
        return register_user(data=data, authentication="jwt")
