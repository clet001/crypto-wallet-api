"""DTO schemas for wallet responses."""

from pydantic import BaseModel

from crypto_api.core.types import format_amount


class WalletResponse(BaseModel):
    """Serialized wallet details returned by wallet endpoints."""

    wallet_id: str
    currency: str
    balance: str
    created_at: str

    @classmethod
    def from_model(cls, wallet) -> "WalletResponse":
        """Map a Wallet entity to a response DTO."""
        return cls(
            wallet_id=str(wallet.wallet_id),
            currency=wallet.currency,
            balance=format_amount(wallet.balance),
            created_at=wallet.created_at.isoformat(),
        )


class WalletBalanceResponse(BaseModel):
    """Serialized wallet balance summary."""

    wallet_id: str
    currency: str
    balance: str

    @classmethod
    def from_model(cls, wallet) -> "WalletBalanceResponse":
        """Map a Wallet entity to a balance DTO."""
        return cls(
            wallet_id=str(wallet.wallet_id),
            currency=wallet.currency,
            balance=format_amount(wallet.balance),
        )
