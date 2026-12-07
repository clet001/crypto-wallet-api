"""HTTP presentation helpers for translating domain errors at the API boundary."""

from collections.abc import Awaitable, Callable
from typing import TypeVar

from lenapi import HTTPException

from crypto_api.core.exceptions import (
    ConflictError,
    DomainError,
    InvalidOperationError,
    ResourceNotFoundError,
)

T = TypeVar("T")

_DOMAIN_STATUS_CODES: dict[type[DomainError], int] = {
    ResourceNotFoundError: 404,
    InvalidOperationError: 400,
    ConflictError: 409,
}


def to_http_exception(exc: DomainError) -> HTTPException:
    """Translate a domain exception into its corresponding HTTPException."""
    for error_type, status_code in _DOMAIN_STATUS_CODES.items():
        if isinstance(exc, error_type):
            return HTTPException(status_code, exc.message)
    return HTTPException(400, exc.message)


async def execute_async_use_case(operation: Awaitable[T]) -> T:
    """Await a service operation and convert any DomainError into HTTPException."""
    try:
        return await operation
    except DomainError as exc:
        raise to_http_exception(exc) from exc


def execute_sync_use_case(operation: Callable[[], T]) -> T:
    """Execute a synchronous service operation and convert any DomainError."""
    try:
        return operation()
    except DomainError as exc:
        raise to_http_exception(exc) from exc
