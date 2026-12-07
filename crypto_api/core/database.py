"""Database session and Unit of Work abstractions for MySQL persistence."""

from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Protocol, TypeVar

from lenapi import HTTPException
from lenapi.models import _async_session
from lenapi.transaction import transaction
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from crypto_api.core.exceptions import ConflictError

T = TypeVar("T")


class UnitOfWork(Protocol):
    """Abstraction over atomic transactional boundaries."""

    def atomic(self) -> AbstractAsyncContextManager[None]:
        """Return an async context manager wrapping a single atomic transaction."""


class LenAPIUnitOfWork:
    """LenAPI AsyncDatabase-backed Unit of Work for MySQL transactions."""

    def __init__(self, async_database) -> None:
        self._async_database = async_database

    @asynccontextmanager
    async def atomic(self):
        """Execute repository operations in a single commit/rollback unit."""
        try:
            async with transaction.atomic(self._async_database):
                yield
        except IntegrityError as exc:
            raise ConflictError("Duplicate or conflicting data") from exc
        except OperationalError as exc:
            raise ConflictError("Database operation conflicted or aborted") from exc


def current_async_session() -> AsyncSession:
    """Return the active request-scoped or atomic AsyncSession."""
    return _async_session()


async def run_persistence_write(operation) -> T:
    """Execute an ORM write operation and translate persistence conflicts."""
    try:
        return await operation
    except IntegrityError as exc:
        raise ConflictError("Duplicate or conflicting data") from exc
    except HTTPException as exc:
        if exc.status_code == 409:
            raise ConflictError(exc.detail) from exc
        raise
