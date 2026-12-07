"""Framework model registry exporting all sector ORM models for LenAPI and Alembic."""

from crypto_api.apps.transactions.models import Transaction
from crypto_api.apps.wallets.models import Wallet

__all__ = ["Transaction", "Wallet"]
