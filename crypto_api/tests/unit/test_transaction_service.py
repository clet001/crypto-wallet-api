"""Unit tests for TransactionService business rules, rollback, and lock ordering."""

import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from crypto_api.apps.transactions.services import TransactionService
from crypto_api.core.exceptions import (
    ConflictError,
    InvalidOperationError,
    ResourceNotFoundError,
)
from crypto_api.tests.fakes import (
    FakeTransactionRepository,
    FakeUnitOfWork,
    FakeWalletRepository,
)


def _build_service(*, fail_on_create: bool = False):
    wallet_repo = FakeWalletRepository()
    tx_repo = FakeTransactionRepository(fail_on_create=fail_on_create)
    uow = FakeUnitOfWork(wallet_repo, tx_repo)
    service = TransactionService(
        unit_of_work=uow,
        wallet_repository=wallet_repo,
        transaction_repository=tx_repo,
    )
    return service, uow, wallet_repo, tx_repo


def test_deposit_credits_wallet_and_records_transaction():
    async def run():
        service, uow, wallet_repo, tx_repo = _build_service()
        wallet = await wallet_repo.create(
            owner_id=1,
            currency="BTC",
            initial_balance=Decimal("0"),
        )

        updated, record = await service.deposit(
            owner_id=1,
            wallet_id=wallet.wallet_id,
            amount=Decimal("1.50000000"),
        )

        assert updated.balance == Decimal("1.50000000")
        assert record.transaction_type == "deposit"
        assert record.amount == Decimal("1.50000000")
        assert uow.commits == 1
        assert uow.rollbacks == 0
        assert len(tx_repo.items) == 1

    asyncio.run(run())


def test_deposit_rolls_back_wallet_balance_when_transaction_write_fails():
    async def run():
        service, uow, wallet_repo, tx_repo = _build_service(fail_on_create=True)
        wallet = await wallet_repo.create(
            owner_id=1,
            currency="BTC",
            initial_balance=Decimal("0.25000000"),
        )

        with pytest.raises(ConflictError):
            await service.deposit(
                owner_id=1,
                wallet_id=wallet.wallet_id,
                amount=Decimal("1.00000000"),
            )

        stored = await wallet_repo.get_by_wallet_id_and_owner(wallet.wallet_id, 1)
        assert stored is not None
        assert stored.balance == Decimal("0.25000000")
        assert uow.commits == 0
        assert uow.rollbacks == 1
        assert tx_repo.items == []

    asyncio.run(run())


def test_transfer_validates_balances_and_locks_wallets_in_deterministic_order():
    async def run():
        service, uow, wallet_repo, _ = _build_service()
        w1 = await wallet_repo.create(
            owner_id=1,
            currency="BTC",
            initial_balance=Decimal("3.00000000"),
        )
        w2 = await wallet_repo.create(
            owner_id=1,
            currency="BTC",
            initial_balance=Decimal("3.00000000"),
        )
        # Choose source > destination so lock order differs from argument order.
        source, destination = (w1, w2) if w1.wallet_id > w2.wallet_id else (w2, w1)

        src, dst, record = await service.transfer(
            owner_id=1,
            source_wallet_id=source.wallet_id,
            destination_wallet_id=destination.wallet_id,
            amount=Decimal("1.25000000"),
        )

        assert src.balance == Decimal("1.75000000")
        assert dst.balance == Decimal("4.25000000")
        assert record.transaction_type == "transfer"
        assert wallet_repo.locked_order == sorted((source.wallet_id, destination.wallet_id))
        assert uow.commits == 1

    asyncio.run(run())


def test_transfer_rejects_invalid_operations_and_missing_wallets():
    async def run():
        service, uow, wallet_repo, _ = _build_service()
        btc_wallet = await wallet_repo.create(
            owner_id=1,
            currency="BTC",
            initial_balance=Decimal("0.50000000"),
        )
        eth_wallet = await wallet_repo.create(
            owner_id=1,
            currency="ETH",
            initial_balance=Decimal("0"),
        )
        other_wallet = await wallet_repo.create(
            owner_id=2,
            currency="BTC",
            initial_balance=Decimal("0"),
        )
        dest_btc = await wallet_repo.create(
            owner_id=1,
            currency="BTC",
            initial_balance=Decimal("0"),
        )

        with pytest.raises(InvalidOperationError, match="must differ"):
            await service.transfer(1, btc_wallet.wallet_id, btc_wallet.wallet_id, Decimal("0.1"))

        with pytest.raises(InvalidOperationError, match="currencies must match"):
            await service.transfer(1, btc_wallet.wallet_id, eth_wallet.wallet_id, Decimal("0.1"))

        with pytest.raises(InvalidOperationError, match="Insufficient balance"):
            await service.transfer(1, btc_wallet.wallet_id, dest_btc.wallet_id, Decimal("0.8"))

        with pytest.raises(ResourceNotFoundError):
            await service.transfer(1, btc_wallet.wallet_id, other_wallet.wallet_id, Decimal("0.1"))

        with pytest.raises(ResourceNotFoundError):
            await service.transfer(1, btc_wallet.wallet_id, uuid4(), Decimal("0.1"))

        assert uow.commits == 0

    asyncio.run(run())


def test_list_wallet_transactions_enforces_ownership():
    async def run():
        service, _, wallet_repo, _ = _build_service()
        source = await wallet_repo.create(owner_id=1, currency="BTC", initial_balance=Decimal("0"))
        dest = await wallet_repo.create(owner_id=1, currency="BTC", initial_balance=Decimal("0"))

        await service.deposit(1, source.wallet_id, Decimal("2.0"))
        await service.transfer(1, source.wallet_id, dest.wallet_id, Decimal("0.5"))

        source_history = await service.list_wallet_transactions(1, source.wallet_id)
        assert [item.transaction_type for item in source_history] == ["transfer", "deposit"]

        dest_history = await service.list_wallet_transactions(1, dest.wallet_id)
        assert [item.transaction_type for item in dest_history] == ["transfer"]

        with pytest.raises(ResourceNotFoundError):
            await service.list_wallet_transactions(2, source.wallet_id)

    asyncio.run(run())
