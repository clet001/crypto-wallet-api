"""Data access layer for Transaction persistence and history queries."""

from decimal import Decimal
from typing import Protocol

from sqlalchemy import or_, select

from crypto_api.apps.transactions.models import Transaction
from crypto_api.core.database import current_async_session, run_persistence_write


class TransactionRepository(Protocol):
    """Contract for transaction persistence operations."""

    async def create_record(
        self,
        *,
        transaction_type: str,
        source_wallet_pk: int | None,
        destination_wallet_pk: int,
        amount: Decimal,
    ) -> Transaction:
        """Persist a new transaction entry."""

    async def list_for_wallet(self, wallet_pk: int) -> list[Transaction]:
        """Return transactions involving the given wallet ordered newest first."""


class SQLAlchemyTransactionRepository:
    """MySQL/SQLAlchemy implementation of TransactionRepository."""

    async def create_record(
        self,
        *,
        transaction_type: str,
        source_wallet_pk: int | None,
        destination_wallet_pk: int,
        amount: Decimal,
    ) -> Transaction:
        return await run_persistence_write(
            Transaction.acreate(
                transaction_type=transaction_type,
                source_wallet_id=source_wallet_pk,
                destination_wallet_id=destination_wallet_pk,
                amount=amount,
            )
        )

    async def list_for_wallet(self, wallet_pk: int) -> list[Transaction]:
        session = current_async_session()
        statement = (
            select(Transaction)
            .where(
                or_(
                    Transaction.source_wallet_id == wallet_pk,
                    Transaction.destination_wallet_id == wallet_pk,
                )
            )
            .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        )
        result = await session.scalars(statement)
        return list(result.all())
