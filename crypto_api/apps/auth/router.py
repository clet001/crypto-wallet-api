"""HTTP presentation layer for authentication endpoints."""

from lenapi import JSONResponse, Router

from crypto_api.apps.auth.schemas import UserRegistration
from crypto_api.apps.auth.services import AuthService


def create_auth_router(auth_service: AuthService) -> Router:
    """Build the router exposing account registration routes."""
    router = Router(prefix="/auth", tag_name="Authentication")

    @router.post("/register")
    def register(data: UserRegistration):
        result = auth_service.register(data)
        return JSONResponse(result, status_code=201)

    return router
