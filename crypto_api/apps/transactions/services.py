"""Business service layer for deposits, transfers, and transaction history."""

from decimal import Decimal
from uuid import UUID

from crypto_api.apps.transactions.models import Transaction
from crypto_api.apps.transactions.repositories import TransactionRepository
from crypto_api.apps.wallets.models import Wallet
from crypto_api.apps.wallets.repositories import WalletRepository
from crypto_api.core.database import UnitOfWork
from crypto_api.core.exceptions import InvalidOperationError, ResourceNotFoundError


class TransactionService:
    """Application service orchestrating atomic balance changes and ledger records."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        wallet_repository: WalletRepository,
        transaction_repository: TransactionRepository,
    ) -> None:
        self._uow = unit_of_work
        self._wallet_repo = wallet_repository
        self._transaction_repo = transaction_repository

    async def deposit(
        self,
        owner_id: int,
        wallet_id: UUID,
        amount: Decimal,
    ) -> tuple[Wallet, Transaction]:
        """Atomically credit an owned wallet and record a deposit transaction."""
        async with self._uow.atomic():
            wallet = await self._wallet_repo.get_by_wallet_id_and_owner(
                wallet_id,
                owner_id,
                for_update=True,
            )
            if wallet is None:
                raise ResourceNotFoundError("Wallet not found")

            wallet.balance += amount
            await self._wallet_repo.save(wallet)

            record = await self._transaction_repo.create_record(
                transaction_type="deposit",
                source_wallet_pk=None,
                destination_wallet_pk=wallet.id,
                amount=amount,
            )

        return wallet, record

    async def transfer(
        self,
        owner_id: int,
        source_wallet_id: UUID,
        destination_wallet_id: UUID,
        amount: Decimal,
    ) -> tuple[Wallet, Wallet, Transaction]:
        """Atomically transfer funds between two wallets owned by the same user."""
        if source_wallet_id == destination_wallet_id:
            raise InvalidOperationError("Source and destination wallets must differ")

        async with self._uow.atomic():
            wallets = await self._wallet_repo.get_pair_for_update(
                source_wallet_id,
                destination_wallet_id,
                owner_id,
            )
            source = wallets.get(source_wallet_id)
            destination = wallets.get(destination_wallet_id)
            if source is None or destination is None:
                raise ResourceNotFoundError("Wallet not found")

            self._validate_transfer(source, destination, amount)

            source.balance -= amount
            destination.balance += amount
            await self._wallet_repo.save(source)
            await self._wallet_repo.save(destination)

            record = await self._transaction_repo.create_record(
                transaction_type="transfer",
                source_wallet_pk=source.id,
                destination_wallet_pk=destination.id,
                amount=amount,
            )

        return source, destination, record

    async def list_wallet_transactions(
        self,
        owner_id: int,
        wallet_id: UUID,
    ) -> list[Transaction]:
        """Return transaction history for an owned wallet ordered newest first."""
        wallet = await self._wallet_repo.get_by_wallet_id_and_owner(
            wallet_id,
            owner_id,
        )
        if wallet is None:
            raise ResourceNotFoundError("Wallet not found")
        return await self._transaction_repo.list_for_wallet(wallet.id)

    @staticmethod
    def _validate_transfer(source: Wallet, destination: Wallet, amount: Decimal) -> None:
        if source.currency != destination.currency:
            raise InvalidOperationError("Wallet currencies must match")
        if source.balance < amount:
            raise InvalidOperationError("Insufficient balance")
