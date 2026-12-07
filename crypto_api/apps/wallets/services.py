"""Business service layer for wallet lifecycle and balance queries."""

from decimal import Decimal
from uuid import UUID

from crypto_api.apps.wallets.models import Wallet
from crypto_api.apps.wallets.repositories import WalletRepository
from crypto_api.core.exceptions import ResourceNotFoundError
from crypto_api.core.types import SUPPORTED_CURRENCY


class WalletService:
    """Application service managing user-owned wallets."""

    def __init__(self, wallet_repository: WalletRepository) -> None:
        self._wallet_repo = wallet_repository

    async def create_wallet(
        self,
        owner_id: int,
        currency: str = SUPPORTED_CURRENCY,
    ) -> Wallet:
        """Create a zero-balance wallet owned by the authenticated user."""
        return await self._wallet_repo.create(
            owner_id=owner_id,
            currency=currency,
            initial_balance=Decimal("0"),
        )

    async def list_wallets(self, owner_id: int) -> list[Wallet]:
        """List all wallets belonging to the authenticated user."""
        return await self._wallet_repo.list_by_owner(owner_id)

    async def get_wallet(self, owner_id: int, wallet_id: UUID) -> Wallet:
        """Fetch an owned wallet or raise ResourceNotFoundError."""
        wallet = await self._wallet_repo.get_by_wallet_id_and_owner(
            wallet_id,
            owner_id,
        )
        if wallet is None:
            raise ResourceNotFoundError("Wallet not found")
        return wallet
