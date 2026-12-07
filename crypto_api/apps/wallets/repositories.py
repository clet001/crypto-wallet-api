"""Data access layer for Wallet persistence and MySQL row-level locking."""

from decimal import Decimal
from typing import Protocol
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crypto_api.apps.wallets.models import Wallet
from crypto_api.core.database import current_async_session, run_persistence_write


class WalletRepository(Protocol):
    """Contract for wallet persistence operations."""

    async def create(
        self,
        *,
        owner_id: int,
        currency: str,
        initial_balance: Decimal,
    ) -> Wallet:
        """Create and persist a new wallet."""

    async def list_by_owner(self, owner_id: int) -> list[Wallet]:
        """Return all wallets owned by the given user."""

    async def get_by_wallet_id_and_owner(
        self,
        wallet_id: UUID,
        owner_id: int,
        *,
        for_update: bool = False,
    ) -> Wallet | None:
        """Fetch a wallet by public UUID and owner, optionally locking its row."""

    async def get_pair_for_update(
        self,
        first_wallet_id: UUID,
        second_wallet_id: UUID,
        owner_id: int,
    ) -> dict[UUID, Wallet]:
        """Lock and return two owner wallets in deterministic UUID order."""

    async def save(self, wallet: Wallet) -> Wallet:
        """Persist mutations made to an existing wallet."""


class SQLAlchemyWalletRepository:
    """MySQL/SQLAlchemy implementation of WalletRepository."""

    async def create(
        self,
        *,
        owner_id: int,
        currency: str,
        initial_balance: Decimal,
    ) -> Wallet:
        return await run_persistence_write(
            Wallet.acreate(
                owner_id=owner_id,
                currency=currency,
                balance=initial_balance,
            )
        )

    async def list_by_owner(self, owner_id: int) -> list[Wallet]:
        return list(await Wallet.afilter(owner_id=owner_id).all())

    async def get_by_wallet_id_and_owner(
        self,
        wallet_id: UUID,
        owner_id: int,
        *,
        for_update: bool = False,
    ) -> Wallet | None:
        session = current_async_session()
        return await self._fetch_wallet(session, wallet_id, owner_id, for_update=for_update)

    async def get_pair_for_update(
        self,
        first_wallet_id: UUID,
        second_wallet_id: UUID,
        owner_id: int,
    ) -> dict[UUID, Wallet]:
        # Lock rows in deterministic UUID order to prevent InnoDB deadlocks.
        ordered_ids = sorted((first_wallet_id, second_wallet_id))
        session = current_async_session()
        locked: dict[UUID, Wallet] = {}
        for wid in ordered_ids:
            wallet = await self._fetch_wallet(session, wid, owner_id, for_update=True)
            if wallet is not None:
                locked[wid] = wallet
        return locked

    async def save(self, wallet: Wallet) -> Wallet:
        return await run_persistence_write(wallet.asave())

    @staticmethod
    async def _fetch_wallet(
        session: AsyncSession,
        wallet_id: UUID,
        owner_id: int,
        *,
        for_update: bool,
    ) -> Wallet | None:
        statement = select(Wallet).where(
            Wallet.wallet_id == wallet_id,
            Wallet.owner_id == owner_id,
        )
        if for_update:
            statement = statement.with_for_update()
        return await session.scalar(statement)
