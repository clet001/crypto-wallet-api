"""Shared fakes and builders for unit and ASGI contract tests."""

from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

from crypto_api.core.exceptions import ConflictError


class FakeUnitOfWork:
    """In-memory Unit of Work tracking commit and rollback boundaries."""

    def __init__(self, wallet_repo: "FakeWalletRepository", tx_repo: "FakeTransactionRepository") -> None:
        self._wallet_repo = wallet_repo
        self._tx_repo = tx_repo
        self.commits = 0
        self.rollbacks = 0

    @asynccontextmanager
    async def atomic(self):
        wallet_snapshot = deepcopy(self._wallet_repo.items)
        tx_snapshot = deepcopy(self._tx_repo.items)
        try:
            yield
        except Exception:
            self._wallet_repo.items = wallet_snapshot
            self._tx_repo.items = tx_snapshot
            self.rollbacks += 1
            raise
        else:
            self.commits += 1


class FakeWalletRepository:
    """In-memory WalletRepository recording lock acquisition order."""

    def __init__(self) -> None:
        self.items: dict[int, SimpleNamespace] = {}
        self._next_id = 1
        self.locked_order: list[UUID] = []

    async def create(
        self,
        *,
        owner_id: int,
        currency: str,
        initial_balance: Decimal,
    ) -> SimpleNamespace:
        wallet = SimpleNamespace(
            id=self._next_id,
            wallet_id=uuid4(),
            owner_id=owner_id,
            currency=currency,
            balance=initial_balance,
            created_at=datetime.now(timezone.utc),
        )
        self._next_id += 1
        self.items[wallet.id] = wallet
        return wallet

    async def list_by_owner(self, owner_id: int) -> list[SimpleNamespace]:
        return [w for w in self.items.values() if w.owner_id == owner_id]

    async def get_by_wallet_id_and_owner(
        self,
        wallet_id: UUID,
        owner_id: int,
        *,
        for_update: bool = False,
    ) -> SimpleNamespace | None:
        if for_update:
            self.locked_order.append(wallet_id)
        for wallet in self.items.values():
            if wallet.wallet_id == wallet_id and wallet.owner_id == owner_id:
                return wallet
        return None

    async def get_pair_for_update(
        self,
        first_wallet_id: UUID,
        second_wallet_id: UUID,
        owner_id: int,
    ) -> dict[UUID, SimpleNamespace]:
        locked: dict[UUID, SimpleNamespace] = {}
        for wid in sorted((first_wallet_id, second_wallet_id)):
            wallet = await self.get_by_wallet_id_and_owner(
                wid,
                owner_id,
                for_update=True,
            )
            if wallet is not None:
                locked[wid] = wallet
        return locked

    async def save(self, wallet: SimpleNamespace) -> SimpleNamespace:
        self.items[wallet.id] = wallet
        return wallet


class FakeTransactionRepository:
    """In-memory TransactionRepository supporting forced failure simulation."""

    def __init__(self, *, fail_on_create: bool = False) -> None:
        self.items: list[SimpleNamespace] = []
        self._next_id = 1
        self.fail_on_create = fail_on_create

    async def create_record(
        self,
        *,
        transaction_type: str,
        source_wallet_pk: int | None,
        destination_wallet_pk: int,
        amount: Decimal,
    ) -> SimpleNamespace:
        if self.fail_on_create:
            raise ConflictError("Forced transaction persistence failure")
        record = SimpleNamespace(
            id=self._next_id,
            transaction_id=uuid4(),
            transaction_type=transaction_type,
            source_wallet_id=source_wallet_pk,
            destination_wallet_id=destination_wallet_pk,
            amount=amount,
            created_at=datetime.now(timezone.utc),
        )
        self._next_id += 1
        self.items.append(record)
        return record

    async def list_for_wallet(self, wallet_pk: int) -> list[SimpleNamespace]:
        matching = [
            item
            for item in self.items
            if item.source_wallet_id == wallet_pk or item.destination_wallet_id == wallet_pk
        ]
        return sorted(
            matching,
            key=lambda item: (item.created_at, item.id),
            reverse=True,
        )
