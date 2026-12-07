"""Unit tests for request validation and response DTO formatting."""

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

from crypto_api.apps.transactions.schemas import (
    DepositRequest,
    DepositResponse,
    TransactionHistoryItem,
    TransferRequest,
    TransferResponse,
)
from crypto_api.apps.wallets.schemas import WalletBalanceResponse, WalletResponse


def test_amount_schemas_reject_non_positive_or_over_precision_values():
    for bad_amount in ("0", "-1", "0.000000001"):
        with pytest.raises(ValidationError):
            DepositRequest(amount=bad_amount)
        with pytest.raises(ValidationError):
            TransferRequest(
                source_wallet_id=uuid4(),
                destination_wallet_id=uuid4(),
                amount=bad_amount,
            )

    valid = DepositRequest(amount="0.12345678")
    assert valid.amount == Decimal("0.12345678")


def test_response_dtos_format_amounts_and_timestamps():
    now = datetime(2026, 12, 7, 16, 5, 0, tzinfo=timezone.utc)
    wallet = SimpleNamespace(
        wallet_id=uuid4(),
        currency="BTC",
        balance=Decimal("1.5"),
        created_at=now,
    )
    dest = SimpleNamespace(
        wallet_id=uuid4(),
        currency="BTC",
        balance=Decimal("0.5"),
        created_at=now,
    )
    record = SimpleNamespace(
        transaction_id=uuid4(),
        transaction_type="transfer",
        amount=Decimal("0.5"),
        created_at=now,
    )

    assert WalletResponse.from_model(wallet).balance == "1.50000000"
    assert WalletBalanceResponse.from_model(wallet).balance == "1.50000000"
    assert DepositResponse.from_models(wallet, record).balance == "1.50000000"
    transfer_dto = TransferResponse.from_models(wallet, dest, record)
    assert transfer_dto.source_balance == "1.50000000"
    assert transfer_dto.destination_balance == "0.50000000"
    assert TransactionHistoryItem.from_model(record).created_at == now.isoformat()
