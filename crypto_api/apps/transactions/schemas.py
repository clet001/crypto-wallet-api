"""DTO schemas for deposits, transfers, and transaction history."""

from uuid import UUID

from pydantic import BaseModel

from crypto_api.core.types import WalletAmount, format_amount


class DepositRequest(BaseModel):
    """Input payload for simulating a wallet deposit."""

    amount: WalletAmount


class DepositResponse(BaseModel):
    """Serialized response after recording a deposit."""

    message: str
    transaction_id: str
    transaction_type: str
    amount: str
    balance: str

    @classmethod
    def from_models(cls, wallet, record) -> "DepositResponse":
        """Map Wallet and Transaction entities to a deposit response DTO."""
        return cls(
            message="Simulated deposit recorded",
            transaction_id=str(record.transaction_id),
            transaction_type=record.transaction_type,
            amount=format_amount(record.amount),
            balance=format_amount(wallet.balance),
        )


class TransferRequest(BaseModel):
    """Input payload for transferring funds between two owned wallets."""

    source_wallet_id: UUID
    destination_wallet_id: UUID
    amount: WalletAmount


class TransferResponse(BaseModel):
    """Serialized response after completing an internal transfer."""

    transaction_id: str
    transaction_type: str
    amount: str
    source_balance: str
    destination_balance: str

    @classmethod
    def from_models(cls, source, destination, record) -> "TransferResponse":
        """Map source/destination wallets and Transaction to a transfer DTO."""
        return cls(
            transaction_id=str(record.transaction_id),
            transaction_type=record.transaction_type,
            amount=format_amount(record.amount),
            source_balance=format_amount(source.balance),
            destination_balance=format_amount(destination.balance),
        )


class TransactionHistoryItem(BaseModel):
    """Serialized item in a wallet's transaction history."""

    transaction_id: str
    transaction_type: str
    amount: str
    created_at: str

    @classmethod
    def from_model(cls, record) -> "TransactionHistoryItem":
        """Map a Transaction entity to a history item DTO."""
        return cls(
            transaction_id=str(record.transaction_id),
            transaction_type=record.transaction_type,
            amount=format_amount(record.amount),
            created_at=record.created_at.isoformat(),
        )
