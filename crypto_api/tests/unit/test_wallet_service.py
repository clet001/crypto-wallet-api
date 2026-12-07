"""Unit tests for WalletService."""

import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from crypto_api.apps.wallets.services import WalletService
from crypto_api.core.exceptions import ResourceNotFoundError
from crypto_api.tests.fakes import FakeWalletRepository


def test_create_list_and_get_wallet():
    async def run():
        repo = FakeWalletRepository()
        service = WalletService(wallet_repository=repo)

        first = await service.create_wallet(owner_id=1)
        second = await service.create_wallet(owner_id=1)
        other = await service.create_wallet(owner_id=2)

        assert first.currency == "BTC"
        assert first.balance == Decimal("0")
        assert first.owner_id == 1

        owner_wallets = await service.list_wallets(owner_id=1)
        assert {w.wallet_id for w in owner_wallets} == {first.wallet_id, second.wallet_id}

        fetched = await service.get_wallet(owner_id=1, wallet_id=first.wallet_id)
        assert fetched.wallet_id == first.wallet_id

        with pytest.raises(ResourceNotFoundError):
            await service.get_wallet(owner_id=1, wallet_id=other.wallet_id)

        with pytest.raises(ResourceNotFoundError):
            await service.get_wallet(owner_id=1, wallet_id=uuid4())

    asyncio.run(run())
